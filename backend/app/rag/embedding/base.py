"""app/rag/embedding/base.py —— 嵌入模型抽象基类（统一 embed_documents / embed_query 接口）。

为什么要有这一层：解析器、嵌入模型、向量库是项目约定「三处必须可插拔」之一。
上层（rag/pipeline.py、rag/retriever/）只依赖本文件的接口，
因此换实现（本地 sentence-transformers ↔ OpenAI 兼容 API ↔ Ollama）不需要动任何业务代码。

接口为什么拆成两个方法：
    文档与查询的向量化策略可能不同 —— 不少中文模型（如 bge 系列）要求给「查询」加指令前缀
    （"为这个句子生成表示以用于检索相关文章："），而文档侧不加。
    若合并成一个方法，换模型时会静默退化（检索效果变差但不报错），很难排查。

维度约定：dim 必须与 .env 的 EMBEDDING_DIM 一致。
    写进 chunk.embedding 的向量长度若不一致，检索时会直接报错；换模型必须重建索引。
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingError(RuntimeError):
    """嵌入调用失败：网络不通、模型不存在、返回结构异常、维度不匹配等。

    统一成一种异常，上层（pipeline / retriever）只需捕获一次；
    错误信息里带可操作的中文提示，不必再去翻服务端日志。
    """


class BaseEmbedding(ABC):
    """嵌入模型统一接口。"""

    #: 向量维度；由实现类在 __init__ 中确定，用于与配置交叉校验
    dim: int = 0

    @property
    def name(self) -> str:
        """实现标识，用于日志与错误信息。"""
        return type(self).__name__

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """批量向量化（建索引时用）。返回顺序必须与入参严格一致。"""

    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        """单条向量化（检索提问时用）。"""

    def embed_batch(self, texts: list[str], batch_size: int = 16) -> list[list[float]]:
        """按批切分后逐批调用 embed_documents。

        存在的理由：一次性提交上千条切片会被服务端拒绝（请求体过大 / 触发限流），
        分片逻辑放在基类，避免每个实现各写一遍。
        """
        if not texts:
            return []
        step = max(1, batch_size)
        vectors: list[list[float]] = []
        for start in range(0, len(texts), step):
            vectors.extend(self.embed_documents(texts[start : start + step]))
        return vectors

    @staticmethod
    def l2_normalize(vector: list[float]) -> list[float]:
        """L2 归一化。

        归一化后余弦相似度等价于点积，向量库实现可以更简单、更快；
        很多接口（含 bge 系列）本身就返回归一化结果，这里是通用兜底。
        """
        norm = sum(v * v for v in vector) ** 0.5
        if norm == 0:
            return list(vector)
        return [v / norm for v in vector]

    def close(self) -> None:
        """释放底层资源（HTTP 连接池 / 模型显存）。默认无操作。"""
        return None
