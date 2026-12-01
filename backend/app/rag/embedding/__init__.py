"""app/rag/embedding/__init__.py —— 嵌入模型工厂：按配置返回 OpenAI 兼容实现。

上层只调用 ``get_embedding()``，不直接 import 具体实现类：
    from app.rag.embedding import get_embedding
    vector = get_embedding().embed_query("什么是装饰器")

可选值（.env 的 EMBEDDING_PROVIDER）：
    api     云端 OpenAI 兼容接口（阿里云 DashScope / 硅基流动 / 智谱 / 通义等）
    ollama  本地 Ollama（走 OpenAI 兼容协议）
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.rag.embedding.api_embedding import ApiEmbedding
from app.rag.embedding.base import BaseEmbedding, EmbeddingError

OLLAMA_DEFAULT_BASE_URL = "http://localhost:11434/v1"

__all__ = ["BaseEmbedding", "EmbeddingError", "ApiEmbedding", "get_embedding", "reset_embedding"]


def build_embedding() -> BaseEmbedding:
    """按当前配置构造一个嵌入实现。"""
    provider = (settings.embedding_provider or "api").strip().lower()

    if provider in {"api", "ollama"}:
        base_url = settings.embedding_base_url or (
            OLLAMA_DEFAULT_BASE_URL if provider == "ollama" else ""
        )
        return ApiEmbedding(
            model=settings.embedding_model,
            base_url=base_url,
            api_key=settings.embedding_api_key,
            dim=settings.embedding_dim,
            batch_size=settings.embedding_batch_size,
            timeout=settings.embedding_timeout,
        )

    raise EmbeddingError(f"未知的 EMBEDDING_PROVIDER：{provider}（可选 api / ollama）")


@lru_cache(maxsize=1)
def get_embedding() -> BaseEmbedding:
    """进程内单例（复用 httpx 连接池，避免每次新建拖慢检索）。"""
    return build_embedding()


def reset_embedding() -> None:
    """清掉单例（改配置后或测试中需要重建时调用）。"""
    get_embedding.cache_clear()
