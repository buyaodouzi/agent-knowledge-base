"""app/api/v1/retrieve.py —— RAG 检索接口：query → 向量召回 → 重排序 → 返回切片与引用。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.config import settings
from app.db.session import get_db
from app.models import Document, UserLogin
from app.rag.embedding import get_embedding
from app.rag.rerank import rerank
from app.rag.vectorstore import get_vector_store

router = APIRouter()


class RetrieveRequest(BaseModel):
    query: str
    top_k: int = 5


class RetrieveChunk(BaseModel):
    document_id: int
    document_name: str
    chunk_index: int
    content: str
    score: float


class RetrieveResponse(BaseModel):
    chunks: list[RetrieveChunk]


@router.post("", response_model=RetrieveResponse)
async def retrieve(payload: RetrieveRequest, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> RetrieveResponse:
    query = payload.query.strip()
    if not query:
        return RetrieveResponse(chunks=[])

    # 1. query 向量化
    embedding = get_embedding()
    query_vector = await embedding.embed_query(query)

    # 2. 向量召回 top_n 候选
    hits = get_vector_store().search(query_vector, top_k=settings.retrieve_top_n)
    if not hits:
        return RetrieveResponse(chunks=[])

    # 3. 重排序精排
    documents = [(h.payload or {}).get("content", "") for h in hits]
    reranked = await rerank(query, documents, top_n=payload.top_k)

    # 4. 批量查文档名（引用出处）
    doc_ids = {(h.payload or {}).get("document_id") for h in hits}
    doc_rows = (await db.execute(select(Document).where(Document.id.in_(doc_ids)))).scalars().all()
    doc_names = {d.id: d.name for d in doc_rows}

    # 5. 组装返回
    chunks: list[RetrieveChunk] = []
    for r in reranked:
        idx = r["index"]
        if idx >= len(hits):
            continue
        p = hits[idx].payload or {}
        doc_id = p.get("document_id")
        chunks.append(
            RetrieveChunk(
                document_id=doc_id,
                document_name=doc_names.get(doc_id, ""),
                chunk_index=p.get("chunk_index", 0),
                content=p.get("content", ""),
                score=round(r["score"], 4),
            )
        )
    return RetrieveResponse(chunks=chunks)
