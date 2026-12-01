"""app/rag/vectorstore/__init__.py —— 向量库适配层：导出 Qdrant 实现与工厂。"""
from app.rag.vectorstore.base import BaseVectorStore
from app.rag.vectorstore.qdrant_store import QdrantStore, get_vector_store

__all__ = ["BaseVectorStore", "QdrantStore", "get_vector_store"]
