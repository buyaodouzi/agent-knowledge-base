"""app/rag/embedding/local_embedding.py —— 本地嵌入实现（sentence-transformers）。

当前默认**不启用**（.env 的 EMBEDDING_PROVIDER=ollama 走 API 方案）；
保留完整实现是给未来留后路：需要「领域微调」或用到 Ollama 库里没有的模型时，
装好 torch + sentence-transformers，把 EMBEDDING_PROVIDER 改成 local 即可，业务代码零改动。

关键设计：torch / sentence_transformers 采用**延迟导入** —— 只在真正实例化本类时才 import。
因此不启用本地方案时，这两个重量级依赖（约 2–3 GB）完全不参与运行，
pip 没装也不影响 api / ollama 方案正常工作。
"""
from __future__ import annotations

from app.rag.embedding.base import BaseEmbedding, EmbeddingError


class LocalEmbedding(BaseEmbedding):
    """本地 sentence-transformers 嵌入。"""

    def __init__(
        self,
        model_name: str,
        dim: int = 0,
        batch_size: int = 32,
        query_instruction: str = "",
        device: str | None = None,
    ) -> None:
        try:
            # 延迟导入：让 torch 成为「可选依赖」，而不是全项目的硬依赖
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise EmbeddingError(
                "未安装 sentence-transformers，无法使用 local 嵌入方案。"
                "请执行：pip install sentence-transformers，"
                "或把 .env 的 EMBEDDING_PROVIDER 改为 ollama / api。"
            ) from exc

        if not model_name:
            raise EmbeddingError("EMBEDDING_MODEL 未配置")

        try:
            self._model = SentenceTransformer(model_name, device=device)
        except Exception as exc:  # 模型下载失败 / 本地路径不存在 / 显存不足
            raise EmbeddingError(f"加载本地嵌入模型失败：{model_name}（{exc}）") from exc

        self.model_name = model_name
        self.batch_size = max(1, batch_size)
        self.query_instruction = query_instruction or ""

        # 以模型自身报告的维度为准，再与配置交叉校验（同 api 实现，避免换模型忘改配置）
        actual = int(self._model.get_sentence_embedding_dimension() or 0)
        self.dim = dim or actual
        if dim and actual and dim != actual:
            raise EmbeddingError(
                f"向量维度不匹配：模型 {model_name} 实际 {actual} 维，"
                f"但 EMBEDDING_DIM 配置为 {dim}。请修正 .env 后重建索引。"
            )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model.encode(
            list(texts),
            batch_size=self.batch_size,
            normalize_embeddings=True,  # 归一化后可直接用点积算余弦相似度
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return [vector.tolist() for vector in vectors]

    def embed_query(self, text: str) -> list[float]:
        # bge 等模型要求查询侧加指令前缀，文档侧不加（见 base.py 的说明）
        return self.embed_documents([self.query_instruction + text])[0]

    def close(self) -> None:
        """释放模型占用（主要是显存）。"""
        self._model = None  # type: ignore[assignment]
