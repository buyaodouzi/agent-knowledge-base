"""app/rag/vectorstore/base.py —— 向量库抽象基类。

三处可插拔之一：上层只依赖本接口，换实现（Qdrant / FAISS / MySQL）不影响业务。
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class BaseVectorStore(ABC):
    """向量库统一接口。"""

    @abstractmethod
    def add(self, ids: list[int], vectors: list[list[float]], payloads: list[dict]) -> None:
        """批量写入向量 + payload。"""

    @abstractmethod
    def delete_by_document(self, document_id: int) -> None:
        """删除某文档的所有向量。"""

    def search(self, query_vector: list[float], top_k: int = 5) -> list:
        """语义检索，返回命中列表。默认实现由子类提供。"""
        raise NotImplementedError
