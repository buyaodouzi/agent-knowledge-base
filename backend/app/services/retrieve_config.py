"""app/services/retrieve_config.py —— 检索策略运行时配置。

settings 提供默认值，`system_config` 表（config_key 前缀 `retrieve.`）提供运行时覆盖，
前端「检索策略配置页」读写此配置，无需重启即可调整检索模式 / 查询改写 / HyDE / GraphRAG。
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import SystemConfig

_PREFIX = "retrieve."

# 允许运行时覆盖的键及其取值域
_MODE_KEYS = {"retrieve_mode"}  # dense / sparse / hybrid
_BOOL_KEYS = {"retrieve_query_rewrite", "retrieve_hyde", "graph_retrieval_enabled"}
_INT_KEYS = {"graph_retrieval_top_k", "rrf_k"}
_RUNTIME_KEYS = _MODE_KEYS | _BOOL_KEYS | _INT_KEYS


def _defaults() -> dict[str, Any]:
    return {
        "retrieve_mode": settings.retrieve_mode,
        "retrieve_query_rewrite": settings.retrieve_query_rewrite,
        "retrieve_hyde": settings.retrieve_hyde,
        "graph_retrieval_enabled": settings.graph_retrieval_enabled,
        "graph_retrieval_top_k": settings.graph_retrieval_top_k,
        "rrf_k": settings.rrf_k,
    }


async def get_effective_config(db: AsyncSession) -> dict[str, Any]:
    """返回检索策略生效配置 = settings 默认值 + system_config 运行时覆盖。"""
    cfg = _defaults()
    rows = (
        await db.execute(
            select(SystemConfig).where(SystemConfig.config_key.like(f"{_PREFIX}%"))
        )
    ).scalars().all()
    for row in rows:
        key = row.config_key[len(_PREFIX):]
        value = row.config_value
        if key in _BOOL_KEYS:
            cfg[key] = value.strip().lower() in ("1", "true", "yes", "on")
        elif key in _INT_KEYS:
            try:
                cfg[key] = int(value)
            except (TypeError, ValueError):
                continue  # 非法整型忽略，保留默认
        elif key in _MODE_KEYS:
            if value in ("dense", "sparse", "hybrid"):
                cfg[key] = value
    return cfg


async def set_runtime_config(db: AsyncSession, updates: dict[str, Any]) -> dict[str, Any]:
    """校验并写回运行时覆盖（upsert 到 system_config），返回生效后的完整配置。"""
    for key, value in updates.items():
        if key not in _RUNTIME_KEYS or value is None:
            continue
        if key in _BOOL_KEYS:
            normalized = "true" if bool(value) else "false"
        elif key in _INT_KEYS:
            try:
                int(value)
            except (TypeError, ValueError):
                raise ValueError(f"{key} 必须是整数")
            normalized = str(int(value))
        else:  # _MODE_KEYS
            if value not in ("dense", "sparse", "hybrid"):
                raise ValueError(f"retrieve_mode 取值非法：{value}（应为 dense/sparse/hybrid）")
            normalized = value

        config_key = f"{_PREFIX}{key}"
        row = (
            await db.execute(
                select(SystemConfig).where(SystemConfig.config_key == config_key)
            )
        ).scalar_one_or_none()
        if row is not None:
            row.config_value = normalized
        else:
            db.add(SystemConfig(config_key=config_key, config_value=normalized, remark="检索策略运行时覆盖"))
    await db.commit()
    return await get_effective_config(db)
