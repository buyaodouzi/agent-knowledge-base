"""app/rag/rerank.py —— 重排序：阿里云 qwen3-rerank（原生 DashScope 端点，异步）。

流程：向量召回 top_n 候选 → rerank 模型按相关性精排 → 返回排序后的下标与分数。
"""
from __future__ import annotations

import httpx

from app.core.config import settings


async def rerank(query: str, documents: list[str], top_n: int | None = None) -> list[dict]:
    """对候选文档按与 query 的相关性重排序，返回 [{index, score}]（按分数降序）。"""
    if not documents:
        return []

    payload: dict = {
        "model": settings.rerank_model,
        "input": {
            "query": query,
            "documents": documents,
        },
    }
    if top_n is not None:
        payload["parameters"] = {"top_n": top_n}

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                settings.rerank_base_url,
                headers={"Authorization": f"Bearer {settings.embedding_api_key}"},
                json=payload,
            )
        if resp.status_code != 200:
            raise RuntimeError(f"Rerank API {resp.status_code}: {resp.text[:300]}")

        results = (resp.json().get("output") or {}).get("results") or []
        return [
            {"index": r.get("index", 0), "score": r.get("relevance_score", 0.0)}
            for r in results
        ]
    except Exception:  # noqa: BLE001 —— fail-open：重排服务不可用时回退到原始召回顺序
        order = list(range(len(documents)))
        if top_n is not None:
            order = order[:top_n]
        return [{"index": i, "score": 1.0} for i in order]
