"""app/rag/rerank.py —— 重排序：阿里云 qwen3-rerank（原生 DashScope 端点，异步）。

流程：向量召回 top_n 候选 → rerank 模型按相关性精排 → 返回排序后的下标与分数。
"""
from __future__ import annotations

import httpx

from app.core.config import settings


async def rerank(query: str, documents: list[str], top_n: int | None = None) -> list[dict]:
    """对候选文档按与 query 的相关性重排序，返回 [{index, score}]（按分数降序）。"""
    if not documents:
        return []

    payload: dict = {
        "model": settings.rerank_model,
        "input": {
            "query": query,
            "documents": documents,
        },
    }
    if top_n is not None:
        payload["parameters"] = {"top_n": top_n}

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                settings.rerank_base_url,
                headers={"Authorization": f"Bearer {settings.embedding_api_key}"},
                json=payload,
            )
        if resp.status_code != 200:
            raise RuntimeError(f"Rerank API {resp.status_code}: {resp.text[:300]}")

        results = (resp.json().get("output") or {}).get("results") or []
        return [
            {"index": r.get("index", 0), "score": r.get("relevance_score", 0.0)}
            for r in results
        ]
    except Exception:  # noqa: BLE001 —— fail-open：重排服务不可用时回退到原始召回顺序
        return _fallback_order(documents, top_n)


def _fallback_order(documents: list[str], top_n: int | None) -> list[dict]:
    """原始召回顺序兜底：重排失败时按召回序返回。"""
    order = list(range(len(documents)))
    if top_n is not None:
        order = order[:top_n]
    return [{"index": i, "score": 1.0} for i in order]


async def rerank_llm(
    db,
    query: str,
    documents: list[str],
    top_n: int | None = None,
) -> list[dict]:
    """LLM-as-reranker：用大模型对候选文档打分精排（交叉编码器 API 的替代/补充）。

    与 qwen3-rerank 相比，LLM 精排更擅长理解抽象/跨语言的查询意图，但更慢更贵，
    适合在 rerank_mode="llm" 时用于精排少量候选。fail-open：LLM 失败回退原始召回顺序。

    返回 [{index, score}]（按分数降序），结构与 rerank() 一致。
    """
    if not documents:
        return []
    from app.services import llm_client

    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        return _fallback_order(documents, top_n)

    numbered = "\n\n".join(f"[{i}] {doc[:300]}" for i, doc in enumerate(documents))
    prompt = (
        "你是检索精排助手。给定用户查询和一组候选文档，请按与查询的相关性从高到低排序，"
        '并输出 JSON：{"ranking": [文档编号...], "scores": [相关度0~1...]}。'
        "只输出 JSON，不要任何解释。\n\n"
        f"查询：{query}\n\n候选文档：\n{numbered}"
    )
    result = await llm_client.chat_json(
        [{"role": "user", "content": prompt}],
        cfg=cfg,
        temperature=0.0,
        max_tokens=1024,
    )
    if not isinstance(result, dict):
        return _fallback_order(documents, top_n)

    ranking = result.get("ranking")
    if not isinstance(ranking, list):
        return _fallback_order(documents, top_n)

    scores = result.get("scores")
    out: list[dict] = []
    seen: set[int] = set()
    for rank_pos, idx in enumerate(ranking):
        if not isinstance(idx, int) or not (0 <= idx < len(documents)) or idx in seen:
            continue
        seen.add(idx)
        # scores 与 ranking 按位置对齐：scores[i] = ranking[i] 的相关度
        score = 1.0
        if isinstance(scores, list) and rank_pos < len(scores) and isinstance(scores[rank_pos], (int, float)):
            score = float(scores[rank_pos])
        out.append({"index": idx, "score": score})
    # 未出现在 ranking 里的文档排到末尾
    for i in range(len(documents)):
        if i not in seen:
            out.append({"index": i, "score": 0.0})
    if not out:
        return _fallback_order(documents, top_n)
    if top_n is not None:
        out = out[:top_n]
    return out
