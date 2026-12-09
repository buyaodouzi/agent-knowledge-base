"""app/api/v1/retrieve_config.py —— 检索策略配置接口：读取 / 更新运行时检索策略。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.config import settings
from app.db.session import get_db
from app.models import UserLogin
from app.services.retrieve_config import get_effective_config, set_runtime_config

router = APIRouter()


class RetrieveConfigOut(BaseModel):
    # 运行时可调项
    retrieve_mode: str
    retrieve_query_rewrite: bool
    retrieve_hyde: bool
    graph_retrieval_enabled: bool
    graph_retrieval_top_k: int
    rrf_k: int
    # 只读展示项（settings 固定，需重启/env 改）
    retrieve_top_n: int
    retrieve_top_k: int
    retrieve_score_threshold: float
    chunk_strategy: str
    chunk_size: int
    chunk_overlap: int


class RetrieveConfigIn(BaseModel):
    retrieve_mode: str | None = None
    retrieve_query_rewrite: bool | None = None
    retrieve_hyde: bool | None = None
    graph_retrieval_enabled: bool | None = None
    graph_retrieval_top_k: int | None = None
    rrf_k: int | None = None


def _to_out(cfg: dict) -> RetrieveConfigOut:
    return RetrieveConfigOut(
        retrieve_mode=cfg["retrieve_mode"],
        retrieve_query_rewrite=cfg["retrieve_query_rewrite"],
        retrieve_hyde=cfg["retrieve_hyde"],
        graph_retrieval_enabled=cfg["graph_retrieval_enabled"],
        graph_retrieval_top_k=cfg["graph_retrieval_top_k"],
        rrf_k=cfg["rrf_k"],
        retrieve_top_n=settings.retrieve_top_n,
        retrieve_top_k=settings.retrieve_top_k,
        retrieve_score_threshold=settings.retrieve_score_threshold,
        chunk_strategy=settings.chunk_strategy,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )


@router.get("", response_model=RetrieveConfigOut)
async def get_config(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> RetrieveConfigOut:
    cfg = await get_effective_config(db)
    return _to_out(cfg)


@router.put("", response_model=RetrieveConfigOut)
async def put_config(
    payload: RetrieveConfigIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> RetrieveConfigOut:
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    try:
        cfg = await set_runtime_config(db, updates)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return _to_out(cfg)
