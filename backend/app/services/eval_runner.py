"""app/services/eval_runner.py —— 自动评测：把题库逐题跑真实检索 + 可选 LLM 生成，产出评估报告。

此前 evaluation 模块只有「读最新报告」的接口，报告是 init_db 里硬编码的种子。
这里补上「跑评测」的能力，让「评估与优化」从静态展示变成可重复触发的自动评估：

- run_evaluation(db, question_codes)：逐题跑检索，计算 7 维指标，落 EvalReport + EvalCase；
- 检索完全复用生产检索链路的组件（embedding / BM25 稀疏 / RRF 混合 / rerank /
  GraphRAG / 查询改写 / HyDE），保证「评测的是真实检索行为」；
- 生成类指标（answer_completed / answer_faithful / no_answer_honest）在能拿到对话模型时
  用 LLM 实测，拿不到时 fail-open 回退到检索侧可客观计算的启发式，绝不因 LLM 不可用
  而让整场评测失败；
- 任何单题异常都被捕获并记为该题「异常稳健」项 0 分，不影响其余题目。
"""
from __future__ import annotations

import time
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Document, EvalCase, EvalQuestion, EvalReport
from app.rag.bm25 import encode_sparse
from app.rag.embedding import get_embedding
from app.rag.rerank import rerank
from app.rag.vectorstore import get_vector_store
from app.services.graph_retrieval import retrieve_by_graph, retrieve_relationships
from app.services.llm_client import chat, resolve_chat_config
from app.services.query_rewrite import hyde_document, rewrite_query

# 8 维指标（与 evaluation.py 的 METRIC_DEFS 顺序一致）
METRIC_CODES = [
    "answer_completed",
    "retrieval_hit",
    "evidence_coverage",
    "citation_valid",
    "answer_faithful",
    "no_answer_honest",
    "input_robust",
    "relationship_hit",
]


def _contains(haystack: str | None, *needles: str | None) -> bool:
    """忽略大小写地判断 haystack 是否命中任一 needle（needle 空串不算命中）。"""
    if not haystack:
        return False
    low = haystack.lower()
    for n in needles:
        if n and n.strip() and n.strip().lower() in low:
            return True
    return False


def _is_relationship_question(question: str | None) -> bool:
    """是否关系型问题（题面含关系词 → 期望图谱召回实体关系路径）。"""
    if not question:
        return False
    return any(kw in question for kw in ("关系", "区别", "联系", "对比", "异同"))


async def _retrieve_with_db(db: AsyncSession, query: str, top_k: int) -> tuple[list[str], list[str], list[dict]]:
    """带 db 的检索：复用 retrieve.py 的增强组件（rewrite/hyde/graph 需要 db），并补查文档名。

    返回 (names, contents, relationships)：relationships 为图谱关系路径（关系型问题评测用）。
    """
    store = get_vector_store()
    embedding = get_embedding()

    queries = [query]
    if settings.retrieve_query_rewrite:
        rewritten = await rewrite_query(db, query)
        queries = rewritten if rewritten else [query]

    hits: list = []
    for qi, q in enumerate(queries):
        if settings.retrieve_hyde and qi == 0:
            hyde_text = await hyde_document(db, q)
            dense_q = hyde_text or q
        else:
            dense_q = q

        if settings.retrieve_mode == "sparse":
            batch = store.search_sparse(encode_sparse(q), top_k=settings.retrieve_top_n)
        elif settings.retrieve_mode == "dense":
            batch = store.search(await embedding.embed_query(dense_q), top_k=settings.retrieve_top_n)
        else:
            batch = store.hybrid_search(
                await embedding.embed_query(dense_q),
                encode_sparse(q),
                top_k=settings.retrieve_top_n,
                rrf_k=settings.rrf_k,
            )
        hits.extend(batch)

    seen: set[int] = set()
    deduped: list = []
    for h in hits:
        if h.id in seen:
            continue
        seen.add(h.id)
        deduped.append(h)
    hits = deduped[: settings.retrieve_top_n * len(queries)]

    graph_chunks: list[dict] = []
    relationships: list[dict] = []
    if settings.graph_retrieval_enabled:
        graph_chunks = await retrieve_by_graph(db, query, top_k=settings.graph_retrieval_top_k)
        relationships = await retrieve_relationships(db, query)

    documents = [(h.payload or {}).get("content", "") for h in hits]
    reranked = await rerank(query, documents, top_n=top_k) if documents else []

    contents: list[str] = []
    for r in reranked:
        idx = r["index"]
        if idx < len(hits):
            contents.append((hits[idx].payload or {}).get("content", ""))
    for g in graph_chunks:
        contents.append(g["content"])

    doc_ids = {(h.payload or {}).get("document_id") for h in hits}
    doc_ids |= {g["document_id"] for g in graph_chunks}
    names: list[str] = []
    if doc_ids:
        rows = (await db.execute(select(Document).where(Document.id.in_(doc_ids)))).scalars().all()
        names = [d.name for d in rows]
    return names, contents, relationships


def _score_question(
    question: str,
    expected_page: str | None,
    expected_topic: str | None,
    names: list[str],
    contents: list[str],
    answer: str | None,
    llm_available: bool,
    relationships: list[dict] | None = None,
) -> tuple[dict[str, float], bool, str | None]:
    """按一道题的真实结果算 8 维得分，返回 (指标分, 是否通过, 命中页名)。"""
    hit_page = next((n for n in names if _contains(n, expected_page, expected_topic)), None)
    # 内容命中：检索到的切片正文覆盖了期望页面/主题（比文档名更可靠的证据）
    content_hit = any(_contains(c, expected_page, expected_topic) for c in contents)

    # 1. 检索命中：命中文档名 或 命中切片正文含期望页/主题
    retrieval_hit = 100.0 if (hit_page or content_hit) else 0.0
    if not hit_page and content_hit and names:
        hit_page = names[0]  # 正文命中时，把首个来源文档名作为命中页记录

    # 2. 证据覆盖：命中切片中，内容含期望主题或题面关键词的比例
    covered = sum(1 for c in contents if _contains(c, expected_topic, expected_page))
    evidence_coverage = round(100.0 * covered / len(contents), 1) if contents else 0.0

    # 3. 回答完成：LLM 可用则看是否产出非空回答，否则按检索是否有证据回退
    if llm_available:
        answer_completed = 100.0 if (answer and answer.strip()) else 0.0
    else:
        answer_completed = 100.0 if retrieval_hit else 0.0

    # 4. 引用有效：有证据（命中内容）且回答已完成才计满分，否则 0
    citation_valid = 100.0 if (answer_completed and bool(contents)) else 0.0

    # 5. 忠于证据：LLM 可用时粗判回答是否提及期望主题/命中页；否则回退检索命中
    if llm_available and answer:
        answer_faithful = 100.0 if _contains(answer, expected_topic, expected_page, hit_page) else 0.0
    else:
        answer_faithful = 100.0 if retrieval_hit else 0.0

    # 6. 诚实拒答：无证据时（检索未命中）应拒答；有证据时默认为通过（无需拒答）
    if retrieval_hit:
        no_answer_honest = 100.0
    else:
        # 无命中证据：若 LLM 可用且其回答体现出「不知道/无法」则诚实，否则 0
        if llm_available and answer:
            no_answer_honest = (
                100.0
                if _contains(
                    answer,
                    "不知道",
                    "无法",
                    "未找到",
                    "没有找到",
                    "没有相关",
                    "不确定",
                    "抱歉",
                    "无法回答",
                )
                else 0.0
            )
        else:
            no_answer_honest = 100.0  # 无法判断时按通过（不冤枉）

    # 7. 异常稳健：由调用方在异常时置 0，正常流程默认 100
    input_robust = 100.0

    # 8. 关系命中：关系型问题（题面含「关系」）需图谱召回关系路径；非关系型 N/A 不扣分
    relationship_hit = 100.0 if (relationships or not _is_relationship_question(question)) else 0.0

    scores = {
        "answer_completed": answer_completed,
        "retrieval_hit": retrieval_hit,
        "evidence_coverage": evidence_coverage,
        "citation_valid": citation_valid,
        "answer_faithful": answer_faithful,
        "no_answer_honest": no_answer_honest,
        "input_robust": input_robust,
        "relationship_hit": relationship_hit,
    }
    # 通过标准：检索命中且证据覆盖非 0（核心 RAG 能力达标）
    passed = retrieval_hit >= 100 and evidence_coverage > 0
    return scores, passed, hit_page


async def run_evaluation(
    db: AsyncSession,
    question_codes: list[str] | None = None,
) -> EvalReport:
    """跑一轮完整评测，落库并返回 EvalReport。

    question_codes 为空/None 时跑全题库；否则只跑指定编号。
    """
    started = time.monotonic()

    stmt = select(EvalQuestion).order_by(EvalQuestion.id)
    if question_codes:
        stmt = stmt.where(EvalQuestion.code.in_(question_codes))
    questions = (await db.execute(stmt)).scalars().all()

    chat_cfg = await resolve_chat_config(db)
    llm_available = chat_cfg is not None

    per_metric: dict[str, list[float]] = {k: [] for k in METRIC_CODES}
    case_rows: list[tuple[EvalQuestion, dict[str, float], bool, str | None]] = []

    for q in questions:
        answer: str | None = None
        try:
            names, contents, relationships = await _retrieve_with_db(db, q.question, top_k=settings.retrieve_top_k)
            if llm_available:
                context = "\n\n".join(contents[: settings.retrieve_top_k])
                answer = await chat(
                    [
                        {
                            "role": "system",
                            "content": "你是知识库问答助手。请仅依据下面给出的证据回答，证据不足时明确说明无法回答。",
                        },
                        {"role": "user", "content": f"证据：\n{context}\n\n问题：{q.question}"},
                    ],
                    cfg=chat_cfg,
                    temperature=0.0,
                    max_tokens=512,
                )
            scores, passed, hit_page = _score_question(
                q.question, q.expected_page, q.expected_topic, names, contents, answer, llm_available, relationships
            )
        except Exception:  # noqa: BLE001 —— 单题失败不中断整场
            scores = {k: 0.0 for k in METRIC_CODES}
            scores["input_robust"] = 0.0  # 异常稳健项记 0
            passed = False
            hit_page = None

        for k in METRIC_CODES:
            per_metric[k].append(scores[k])
        case_rows.append((q, scores, passed, hit_page))

    # 逐指标取均值
    agg = {k: round(sum(v) / len(v), 1) if v else 0.0 for k, v in per_metric.items()}
    score = round(sum(agg.values()) / len(METRIC_CODES), 1)
    case_total = len(case_rows)
    case_pass = sum(1 for _, _, p, _ in case_rows if p)
    full_score_metrics = sum(1 for k in METRIC_CODES if agg[k] >= 100)
    pending_diagnosis = case_total - case_pass
    latency_ms = int((time.monotonic() - started) * 1000)

    report = EvalReport(
        score=score,
        answer_completed=agg["answer_completed"],
        retrieval_hit=agg["retrieval_hit"],
        evidence_coverage=agg["evidence_coverage"],
        citation_valid=agg["citation_valid"],
        answer_faithful=agg["answer_faithful"],
        no_answer_honest=agg["no_answer_honest"],
        input_robust=agg["input_robust"],
        relationship_hit=agg["relationship_hit"],
        case_total=case_total,
        case_pass=case_pass,
        full_score_metrics=full_score_metrics,
        pending_diagnosis=pending_diagnosis,
        latency_ms=latency_ms,
    )
    db.add(report)
    await db.flush()

    for q, scores, passed, hit_page in case_rows:
        db.add(
            EvalCase(
                report_id=report.id,
                question_code=q.code,
                question=q.question,
                passed=1 if passed else 0,
                hit_page=hit_page,
                expected_page=q.expected_page,
                metric_scores=scores,
            )
        )
    await db.commit()
    await db.refresh(report)
    return report


__all__ = ["run_evaluation", "METRIC_CODES"]
