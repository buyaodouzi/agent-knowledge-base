"""app/rag/embedding/api_embedding.py —— OpenAI 兼容协议的嵌入客户端（异步）。

一个实现同时覆盖云端（阿里云 DashScope / 硅基流动 / 智谱 / 通义等）
与本地 Ollama（base_url 指向 http://localhost:11434/v1）。
"""
from __future__ import annotations

import httpx

from app.rag.embedding.base import BaseEmbedding, EmbeddingError


class ApiEmbedding(BaseEmbedding):
    """通过 OpenAI 兼容的 /v1/embeddings 接口做向量化。"""

    def __init__(
        self,
        model: str,
        base_url: str,
        api_key: str = "",
        dim: int = 0,
        batch_size: int = 16,
        timeout: float = 60.0,
    ) -> None:
        if not model:
            raise EmbeddingError("EMBEDDING_MODEL 未配置")
        if not base_url:
            raise EmbeddingError("EMBEDDING_BASE_URL 未配置")

        self.model = model
        self.dim = dim
        self.batch_size = max(1, batch_size)
        self._base_url = base_url.rstrip("/")
        self._headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key or 'not-needed'}",
        }
        self._client = httpx.AsyncClient(timeout=timeout)
        self._dim_checked = False

    async def _post(self, inputs: list[str]) -> list[list[float]]:
        url = f"{self._base_url}/embeddings"
        try:
            resp = await self._client.post(
                url, json={"model": self.model, "input": inputs}, headers=self._headers
            )
        except httpx.HTTPError as exc:
            raise EmbeddingError(f"嵌入接口请求失败（{url}）：{exc}") from exc

        if resp.status_code >= 400:
            raise EmbeddingError(f"嵌入接口返回 {resp.status_code}：{resp.text[:300]}")

        try:
            payload = resp.json()
        except ValueError as exc:
            raise EmbeddingError(f"嵌入接口返回的不是 JSON：{resp.text[:200]}") from exc

        items = payload.get("data")
        if not isinstance(items, list) or len(items) != len(inputs):
            actual = len(items) if isinstance(items, list) else "非列表"
            raise EmbeddingError(f"嵌入接口返回条数不匹配：期望 {len(inputs)}，实际 {actual}")

        ordered = sorted(items, key=lambda item: item.get("index", 0))
        vectors = [list(item.get("embedding") or []) for item in ordered]
        if vectors:
            await self._assert_dim(vectors[0])
        return vectors

    async def _assert_dim(self, vector: list[float]) -> None:
        if self._dim_checked or not vector:
            return
        actual = len(vector)
        if self.dim and actual != self.dim:
            raise EmbeddingError(
                f"向量维度不匹配：模型 {self.model} 实际返回 {actual} 维，"
                f"但 EMBEDDING_DIM 配置为 {self.dim}。请修正 .env 后重建索引。"
            )
        self.dim = actual
        self._dim_checked = True

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return await self._post(list(texts))

    async def embed_query(self, text: str) -> list[float]:
        vectors = await self._post([text])
        return vectors[0]

    async def close(self) -> None:
        await self._client.aclose()
