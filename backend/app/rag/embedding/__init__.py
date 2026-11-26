"""app/rag/embedding/__init__.py —— 嵌入模型工厂：按配置返回具体实现。

上层只调用 ``get_embedding()``，不直接 import 具体实现类：

    from app.rag.embedding import get_embedding
    vector = get_embedding().embed_query("什么是装饰器")

可选值（.env 的 EMBEDDING_PROVIDER）：
    ollama  本地 Ollama（当前默认）—— 走 OpenAI 兼容协议，无重量级依赖，模型可多应用共用
    api     任意云端 OpenAI 兼容接口（硅基流动 / 智谱 / 通义 / OpenAI 等）
    local   本地 sentence-transformers —— 留作后路：需要领域微调、或 Ollama 缺所需模型时启用
"""
from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.rag.embedding.api_embedding import ApiEmbedding
from app.rag.embedding.base import BaseEmbedding, EmbeddingError
from app.rag.embedding.local_embedding import LocalEmbedding

# Ollama 默认地址：provider=ollama 且未显式配置 base_url 时使用
OLLAMA_DEFAULT_BASE_URL = "http://localhost:11434/v1"

__all__ = [
    "BaseEmbedding",
    "EmbeddingError",
    "ApiEmbedding",
    "LocalEmbedding",
    "build_embedding",
    "get_embedding",
    "reset_embedding",
]


def build_embedding() -> BaseEmbedding:
    """按当前配置构造一个嵌入实现（每次调用都新建，供测试与切换场景使用）。"""
    provider = (settings.embedding_provider or "ollama").strip().lower()

    if provider == "local":
        return LocalEmbedding(
            model_name=settings.embedding_model,
            dim=settings.embedding_dim,
            batch_size=settings.embedding_batch_size,
            query_instruction=settings.embedding_query_instruction,
        )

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

    raise EmbeddingError(f"未知的 EMBEDDING_PROVIDER：{provider}（可选 local / api / ollama）")


@lru_cache(maxsize=1)
def get_embedding() -> BaseEmbedding:
    """进程内单例。

    必须缓存：sentence-transformers 加载模型要数秒到数十秒；
    ApiEmbedding 也复用了 httpx 连接池 —— 每次新建都会明显拖慢检索。
    """
    return build_embedding()


def reset_embedding() -> None:
    """清掉单例（改配置后或测试中需要重建时调用）。"""
    get_embedding.cache_clear()
