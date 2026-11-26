"""app/rag/embedding/api_embedding.py —— OpenAI 兼容协议的嵌入客户端。

一个实现同时覆盖两类后端：
    云端  OpenAI / 硅基流动 / 智谱 / 通义 …（凡提供 ``/v1/embeddings`` 的都能用）
    本地  Ollama，把 base_url 指向 ``http://localhost:11434/v1`` 即可（它兼容该协议）

当前项目默认走 Ollama（EMBEDDING_PROVIDER=ollama）：
    好处是不引入 torch 这类重依赖，且模型只需下载一份、可被多个应用共用。

HTTP 客户端为什么用同步 httpx：
    建索引是后台任务、检索是低频调用，没必要引入异步；
    用同步客户端可避免 async 传染到整条 RAG 链路（loader / splitter / vectorstore 全是同步的）。
"""
from __future__ import annotations

import httpx

from app.rag.embedding.base import BaseEmbedding, EmbeddingError


class ApiEmbedding(BaseEmbedding):
    """通过 OpenAI 兼容的 ``/v1/embeddings`` 接口做向量化。"""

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
            raise EmbeddingError(
                "EMBEDDING_BASE_URL 未配置。"
                "云端示例 https://api.siliconflow.cn/v1；本地 Ollama 用 http://localhost:11434/v1"
            )

        self.model = model
        self.dim = dim
        self.batch_size = max(1, batch_size)
        self._base_url = base_url.rstrip("/")  # 去掉末尾斜杠，避免拼出 //embeddings

        # Ollama 不校验密钥，但部分 OpenAI 兼容服务端要求 Authorization 头存在，
        # 因此没有 key 时给一个占位值，避免直接 401。
        self._headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key or 'not-needed'}",
        }
        self._client = httpx.Client(timeout=timeout)
        self._dim_checked = False

    # ==================== 内部 ====================

    def _post(self, inputs: list[str]) -> list[list[float]]:
        """提交一批文本，返回与入参顺序一致的向量列表。"""
        url = f"{self._base_url}/embeddings"
        try:
            resp = self._client.post(
                url, json={"model": self.model, "input": inputs}, headers=self._headers
            )
        except httpx.HTTPError as exc:
            raise EmbeddingError(
                f"嵌入接口请求失败（{url}）：{exc}。"
                "若用的是 Ollama，请确认已启动并已执行 ollama pull <模型名>"
            ) from exc

        if resp.status_code >= 400:
            # 把服务端正文带出来：常见原因是模型名写错、服务未启动、Key 无效
            raise EmbeddingError(f"嵌入接口返回 {resp.status_code}：{resp.text[:300]}")

        try:
            payload = resp.json()
        except ValueError as exc:
            raise EmbeddingError(f"嵌入接口返回的不是 JSON：{resp.text[:200]}") from exc

        items = payload.get("data")
        if not isinstance(items, list) or len(items) != len(inputs):
            actual = len(items) if isinstance(items, list) else "非列表"
            raise EmbeddingError(f"嵌入接口返回条数不匹配：期望 {len(inputs)}，实际 {actual}")

        # 协议允许 data 乱序，必须按 index 排回去，否则向量会与切片文本错位
        ordered = sorted(items, key=lambda item: item.get("index", 0))
        vectors = [list(item.get("embedding") or []) for item in ordered]
        if vectors:
            self._assert_dim(vectors[0])
        return vectors

    def _assert_dim(self, vector: list[float]) -> None:
        """首次调用时核对实际维度与配置是否一致。

        高频坑：换了模型却忘了改 EMBEDDING_DIM，写进库的向量长度不一，
        检索时要么报错要么结果全错。这里在最早的时刻给出明确提示。
        """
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

    # ==================== 对外接口 ====================

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._post(list(texts))

    def embed_query(self, text: str) -> list[float]:
        vectors = self._post([text])
        return vectors[0]

    def close(self) -> None:
        """关闭底层连接池。"""
        self._client.close()
