"""app/rag/vectorstore/qdrant_store.py —— Qdrant 向量库实现（dense + sparse 混合）。

共享 Qdrant 实例，但用独立 collection（admin_documents），与助手平台文档隔离。
collection 挂两组向量：
  - dense（命名向量）：text-embedding-v4 的 1024 维稠密向量，COSINE；
  - sparse（命名稀疏向量）：BM25 词频稀疏向量，IDF 修正（Modifier.IDF）。

检索时可按需选择 dense / sparse / hybrid（RRF 融合）。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    Modifier,
    PointStruct,
    SparseVector,
    SparseVectorParams,
    VectorParams,
)

from app.core.config import settings
from app.rag.vectorstore.base import BaseVectorStore

DENSE = "dense"
SPARSE = "sparse"


@dataclass
class SearchHit:
    """检索命中结果，兼容原有 search() 的 .payload/.score 用法。"""

    id: int
    payload: dict[str, Any] | None
    score: float


class QdrantStore(BaseVectorStore):
    def __init__(self, host: str, port: int, collection: str, dim: int) -> None:
        self.client = QdrantClient(host=host, port=port)
        self.collection = collection
        self.dim = dim
        self._ensure_collection()

    def _collection_has_sparse(self) -> bool:
        """判断现有 collection 是否已挂稀疏向量（旧集合为单 dense，需重建）。"""
        try:
            info = self.client.get_collection(self.collection)
        except Exception:  # noqa: BLE001 集合不存在等异常交给上层
            return True
        params = getattr(info, "config", None)
        params = getattr(params, "params", None) if params is not None else None
        sparse = getattr(params, "sparse_vectors", None) if params is not None else None
        return bool(sparse)

    def _ensure_collection(self) -> None:
        if self.client.collection_exists(self.collection):
            # 旧集合只有单 dense 向量，无法补挂 sparse，需重建（文档重新索引即可）。
            if not self._collection_has_sparse():
                self.client.delete_collection(self.collection)
            else:
                return
        self.client.create_collection(
            collection_name=self.collection,
            vectors_config={DENSE: VectorParams(size=self.dim, distance=Distance.COSINE)},
            sparse_vectors_config={
                SPARSE: SparseVectorParams(modifier=Modifier.IDF),
            },
        )

    def add(
        self,
        ids: list[int],
        vectors: list[list[float]],
        payloads: list[dict],
        sparse_vectors: list[tuple[list[int], list[float]]] | None = None,
    ) -> None:
        points = []
        for i, (pid, v, p) in enumerate(zip(ids, vectors, payloads)):
            vector: dict[str, Any] = {DENSE: v}
            if sparse_vectors is not None and sparse_vectors[i][0]:
                vector[SPARSE] = SparseVector(
                    indices=sparse_vectors[i][0],
                    values=sparse_vectors[i][1],
                )
            points.append(PointStruct(id=pid, vector=vector, payload=p))
        self.client.upsert(collection_name=self.collection, points=points)

    def delete_by_document(self, document_id: int) -> None:
        self.client.delete(
            collection_name=self.collection,
            points_selector=FilterSelector(
                filter=Filter(
                    must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]
                )
            ),
        )

    def get_vectors(self, ids: list[int]) -> dict[int, list[float]]:
        """按 point id 批量取回 dense 向量（增量重索引复用未变切片的向量）。"""
        if not ids:
            return {}
        records = self.client.retrieve(
            collection_name=self.collection,
            ids=ids,
            with_payload=False,
            with_vectors=True,
        )
        out: dict[int, list[float]] = {}
        for r in records:
            vec = getattr(r, "vector", None)
            if isinstance(vec, dict):
                vec = vec.get(DENSE)
            if isinstance(vec, list) and vec:
                out[r.id] = vec
        return out

    def search(self, query_vector: list[float], top_k: int = 5) -> list[SearchHit]:
        """纯 dense 向量检索。"""
        result = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            using=DENSE,
            limit=top_k,
        )
        return [
            SearchHit(id=p.id, payload=p.payload, score=p.score)
            for p in result.points
        ]

    def search_sparse(
        self, query_sparse: tuple[list[int], list[float]], top_k: int = 5
    ) -> list[SearchHit]:
        """纯 sparse（BM25 风格关键词）检索。"""
        indices, values = query_sparse
        if not indices:
            return []
        result = self.client.query_points(
            collection_name=self.collection,
            query=SparseVector(indices=indices, values=values),
            using=SPARSE,
            limit=top_k,
        )
        return [
            SearchHit(id=p.id, payload=p.payload, score=p.score)
            for p in result.points
        ]

    def hybrid_search(
        self,
        query_vector: list[float],
        query_sparse: tuple[list[int], list[float]],
        top_k: int = 5,
        rrf_k: int = 60,
    ) -> list[SearchHit]:
        """混合检索：dense + sparse 各自召回后做 RRF（Reciprocal Rank Fusion）融合。

        RRF 只依赖「排名」而非「分数」，因此能把 COSINE 分数与 BM25 分数
        公平地合并成单一排序，是工业界主流的轻量融合方案。
        """
        dense_hits = self.search(query_vector, top_k=top_k)
        sparse_hits = self.search_sparse(query_sparse, top_k=top_k)

        rrf: dict[int, float] = {}
        payload_by_id: dict[int, dict[str, Any] | None] = {}
        for rank, h in enumerate(dense_hits):
            rrf[h.id] = rrf.get(h.id, 0.0) + 1.0 / (rrf_k + rank + 1)
            payload_by_id.setdefault(h.id, h.payload)
        for rank, h in enumerate(sparse_hits):
            rrf[h.id] = rrf.get(h.id, 0.0) + 1.0 / (rrf_k + rank + 1)
            payload_by_id.setdefault(h.id, h.payload)

        ranked = sorted(rrf.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        return [
            SearchHit(id=pid, payload=payload_by_id.get(pid), score=score)
            for pid, score in ranked
        ]


def get_vector_store() -> QdrantStore:
    """按配置构建 Qdrant 向量库实例。"""
    return QdrantStore(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
        collection=settings.qdrant_collection,
        dim=settings.embedding_dim,
    )
