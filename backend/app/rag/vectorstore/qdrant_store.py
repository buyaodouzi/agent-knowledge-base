"""app/rag/vectorstore/qdrant_store.py —— Qdrant 向量库实现。

共享 Qdrant 实例，但用独立 collection（admin_documents），与助手平台文档隔离。
"""
from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.core.config import settings
from app.rag.vectorstore.base import BaseVectorStore


class QdrantStore(BaseVectorStore):
    def __init__(self, host: str, port: int, collection: str, dim: int) -> None:
        self.client = QdrantClient(host=host, port=port)
        self.collection = collection
        self.dim = dim
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE),
            )

    def add(self, ids: list[int], vectors: list[list[float]], payloads: list[dict]) -> None:
        points = [
            PointStruct(id=i, vector=v, payload=p)
            for i, v, p in zip(ids, vectors, payloads)
        ]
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

    def search(self, query_vector: list[float], top_k: int = 5) -> list:
        result = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            limit=top_k,
        )
        return result.points


def get_vector_store() -> QdrantStore:
    """按配置构建 Qdrant 向量库实例。"""
    return QdrantStore(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
        collection=settings.qdrant_collection,
        dim=settings.embedding_dim,
    )
