"""app/api/v1/retrieve.py —— RAG 检索接口：query → 增强 → 召回（dense/sparse/hybrid + GraphRAG）→ 重排序 → 返回切片与引用。

检索增强（均可配置开关，默认关闭，失败静默回退）：
- 查询改写（retrieve_query_rewrite）：LLM 改写多路 query 后召回融合；
- HyDE（retrieve_hyde）：LLM 生成假设文档，用其向量替代 query 向量做 dense 检索；
- GraphRAG（graph_retrieval_enabled）：图谱实体命中后补充关联文档切片。
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_visible_document_ids
from app.core.config import settings
from app.db.session import get_db
from app.models import Chunk, Document, UserLogin
from app.rag.bm25 import encode_sparse
from app.rag.embedding import get_embedding
from app.rag.rerank import rerank, rerank_llm
from app.rag.vectorstore import get_vector_store
from app.services.graph_retrieval import answer_relationships, retrieve_by_graph, retrieve_relationships
from app.services.query_rewrite import hyde_document, rewrite_query
from app.services.retrieve_config import get_effective_config

router = APIRouter()


class RetrieveRequest(BaseModel):
    query: str
    top_k: int = 5
    kb_ids: list[int] | None = None  # 知识库过滤：Agent 绑定的知识库 id 列表；空/None = 检索全部


class RetrieveChunk(BaseModel):
    document_id: int
    document_name: str
    chunk_index: int
    content: str
    score: float
    page: int | None = None  # 引用溯源：命中切片所在页码（PDF）
    para: int | None = None  # 引用溯源：命中切片所在段落号（docx）


class RelationshipEvidence(BaseModel):
    document_id: int
    document_name: str = ""


class Relationship(BaseModel):
    source: str
    target: str
    relation: str
    path: list[str]
    kind: str  # direct=直接关系边 / path=多跳路径 / cooccur=同知识页共现
    description: str = ""
    evidence: list[RelationshipEvidence] = []


class RetrieveResponse(BaseModel):
    chunks: list[RetrieveChunk]
    relationships: list[Relationship] = []
    relationship_answer: str | None = None


@router.post("", response_model=RetrieveResponse)
async def retrieve(payload: RetrieveRequest, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> RetrieveResponse:
    query = payload.query.strip()
    if not query:
        return RetrieveResponse(chunks=[])

    store = get_vector_store()
    cfg = await get_effective_config(db)

    # 0. 查询增强：LLM 查询改写（多路召回）
    queries = [query]
    if cfg["retrieve_query_rewrite"]:
        rewritten = await rewrite_query(db, query)
        queries = rewritten if rewritten else [query]

    # 1. 召回：按配置选 dense / sparse / hybrid（RRF 融合）
    #    HyDE：用假设文档的向量替代 query 向量做 dense 检索（仅对原始 query 生效）
    hits: list = []
    embedding = get_embedding()
    for qi, q in enumerate(queries):
        if cfg["retrieve_hyde"] and qi == 0:
            hyde_text = await hyde_document(db, q)
            dense_q = hyde_text or q
        else:
            dense_q = q

        if cfg["retrieve_mode"] == "sparse":
            batch = store.search_sparse(encode_sparse(q), top_k=settings.retrieve_top_n)
        elif cfg["retrieve_mode"] == "dense":
            batch = store.search(await embedding.embed_query(dense_q), top_k=settings.retrieve_top_n)
        else:
            batch = store.hybrid_search(
                await embedding.embed_query(dense_q),
                encode_sparse(q),
                top_k=settings.retrieve_top_n,
                rrf_k=cfg["rrf_k"],
            )
        hits.extend(batch)

    # 多路召回结果按 id 去重（保留首次出现），并截断
    seen: set[int] = set()
    deduped: list = []
    for h in hits:
        if h.id in seen:
            continue
        seen.add(h.id)
        deduped.append(h)
    hits = deduped[: settings.retrieve_top_n * len(queries)]

    # GraphRAG：图谱增强召回（实体命中后补充关联文档切片）+ 实体关系问答
    graph_chunks: list[dict] = []
    relationships: list[dict] = []
    relationship_answer: str | None = None
    if cfg["graph_retrieval_enabled"]:
        graph_chunks = await retrieve_by_graph(db, query, top_k=cfg["graph_retrieval_top_k"])
        relationships = await retrieve_relationships(db, query)
        relationship_answer = await answer_relationships(db, query, relationships)

    # 1.5 权限过滤：非管理员只看 L0/L1 公开文档 + 自己的文档
    visible_ids = await get_visible_document_ids(db, current_user)
    if visible_ids is not None:
        hits = [h for h in hits if (h.payload or {}).get("document_id") in visible_ids]
        graph_chunks = [g for g in graph_chunks if g["document_id"] in visible_ids]
        relationships = [
            r for r in relationships
            if not r.get("evidence")
            or any(e.get("document_id") in visible_ids for e in r.get("evidence", []))
        ]

    # 1.6 知识库过滤：Agent 绑定 kb_ids 时只检索指定知识库（文档归属按 document.kb_id 判定）
    if payload.kb_ids:
        kb_set = set(payload.kb_ids)
        kb_doc_ids = {(h.payload or {}).get("document_id") for h in hits}
        kb_doc_ids |= {g["document_id"] for g in graph_chunks}
        doc_kb: dict[int, int] = {}
        if kb_doc_ids:
            kb_rows = (
                await db.execute(
                    select(Document.id, Document.kb_id).where(Document.id.in_(kb_doc_ids))
                )
            ).all()
            doc_kb = {did: kid for did, kid in kb_rows}
        hits = [h for h in hits if doc_kb.get((h.payload or {}).get("document_id")) in kb_set]
        graph_chunks = [g for g in graph_chunks if doc_kb.get(g["document_id"]) in kb_set]
        relationships = [
            r for r in relationships
            if not r.get("evidence")
            or any(doc_kb.get(e.get("document_id")) in kb_set for e in r.get("evidence", []))
        ]

    if not hits and not graph_chunks and not relationships:
        return RetrieveResponse(chunks=[])

    # 2. 重排序精排（仅对向量/关键词召回结果）
    documents = [(h.payload or {}).get("content", "") for h in hits]
    if settings.rerank_mode == "llm":
        reranked = await rerank_llm(db, query, documents, top_n=payload.top_k) if documents else []
    else:
        reranked = await rerank(query, documents, top_n=payload.top_k) if documents else []

    # 3. 批量查文档名（引用出处）
    doc_ids = {(h.payload or {}).get("document_id") for h in hits}
    doc_ids |= {g["document_id"] for g in graph_chunks}
    doc_rows = (await db.execute(select(Document).where(Document.id.in_(doc_ids)))).scalars().all()
    doc_names = {d.id: d.name for d in doc_rows}

    # 3.5 父文档检索：命中小块 → 回填父块内容（保留完整上下文；旧数据 parent_id 为空则回退小块）
    content_by_child: dict[int, str] = {}
    parent_of_child: dict[int, int] = {}
    if settings.parent_chunk_enabled and hits:
        child_rows = (
            await db.execute(select(Chunk).where(Chunk.id.in_({h.id for h in hits})))
        ).scalars().all()
        parent_ids = {c.parent_id for c in child_rows if c.parent_id}
        parent_content: dict[int, str] = {}
        if parent_ids:
            parent_rows = (
                await db.execute(select(Chunk).where(Chunk.id.in_(parent_ids)))
            ).scalars().all()
            parent_content = {p.id: p.content for p in parent_rows}
        for c in child_rows:
            parent_of_child[c.id] = c.parent_id
            content_by_child[c.id] = parent_content.get(c.parent_id) or c.content

    # 4. 组装返回（向量精排结果在前，图谱补充切片在后；同一父块只保留排序最靠前的一个子块）
    chunks: list[RetrieveChunk] = []
    seen_parents: set[int] = set()
    for r in reranked:
        idx = r["index"]
        if idx >= len(hits):
            continue
        h = hits[idx]
        p = h.payload or {}
        doc_id = p.get("document_id")
        parent_id = parent_of_child.get(h.id)
        if parent_id is not None:
            if parent_id in seen_parents:
                continue
            seen_parents.add(parent_id)
        chunks.append(
            RetrieveChunk(
                document_id=doc_id,
                document_name=doc_names.get(doc_id, ""),
                chunk_index=p.get("chunk_index", 0),
                content=content_by_child.get(h.id, p.get("content", "")),
                score=round(r["score"], 4),
                page=p.get("page"),
                para=p.get("para"),
            )
        )
    for g in graph_chunks:
        chunks.append(
            RetrieveChunk(
                document_id=g["document_id"],
                document_name=g["document_name"],
                chunk_index=g["chunk_index"],
                content=g["content"],
                score=0.0,  # 图谱补充结果无向量分数，置 0 与精排结果区分
            )
        )
    return RetrieveResponse(
        chunks=chunks[: payload.top_k + settings.graph_retrieval_top_k],
        relationships=relationships,
        relationship_answer=relationship_answer,
    )
