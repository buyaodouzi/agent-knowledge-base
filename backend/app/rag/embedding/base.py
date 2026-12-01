"""app/rag/embedding/base.py —— 嵌入模型抽象基类（异步）。

统一 embed_documents / embed_query 接口，上层只依赖本接口，
换实现（OpenAI 兼容 API ↔ Ollama）不影响业务代码。
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingError(RuntimeError):
    """嵌入调用失败：网络不通、模型不存在、返回结构异常、维度不匹配等。"""


class BaseEmbedding(ABC):
    """嵌入模型统一接口（异步）。"""

    dim: int = 0

    @property
    def name(self) -> str:
        return type(self).__name__

    @abstractmethod
    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """批量向量化（建索引时用）。返回顺序必须与入参严格一致。"""

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]:
        """单条向量化（检索提问时用）。"""

    async def embed_batch(self, texts: list[str], batch_size: int = 16) -> list[list[float]]:
        """按批切分后逐批调用 embed_documents。"""
        if not texts:
            return []
        step = max(1, batch_size)
        vectors: list[list[float]] = []
        for start in range(0, len(texts), step):
            vectors.extend(await self.embed_documents(texts[start : start + step]))
        return vectors

    @staticmethod
    def l2_normalize(vector: list[float]) -> list[float]:
        norm = sum(v * v for v in vector) ** 0.5
        if norm == 0:
            return list(vector)
        return [v / norm for v in vector]

    async def close(self) -> None:
        """释放底层资源，默认无操作。"""
        return None
