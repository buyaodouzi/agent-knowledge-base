"""app/api/v1/llm_providers.py —— 模型接入管理（LLM 管理）：模型与 API Key 的增删改查。

Key 安全：api_key_encrypted 存 Fernet 密文，管理界面只回显后 4 位（api_key_masked）。
"""
from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.model_catalog import MODEL_CATALOG
from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.db.session import get_db
from app.models import LlmProvider, UserLogin
from app.schemas.admin import LlmProviderCreate, LlmProviderOut, LlmProviderUpdate, ModelCatalogItem

router = APIRouter()

# 本地 Ollama 入口地址（与 model_catalog 的 Ollama 条目保持一致，backend 在 Docker 内走 host.docker.internal）
_OLLAMA_API_BASE = next(
    (e["api_base"] for e in MODEL_CATALOG if e["provider"] == "Ollama"),
    "http://host.docker.internal:11434/v1",
)


def _to_out(row: LlmProvider) -> LlmProviderOut:
    plain = decrypt_secret(row.api_key_encrypted)
    return LlmProviderOut(
        id=row.id,
        purpose=row.purpose,
        provider=row.provider,
        model=row.model,
        api_base=row.api_base,
        has_key=bool(row.api_key_encrypted),
        api_key_masked=mask_secret(plain),
        dimension=row.dimension,
        temperature=row.temperature,
        num_ctx=row.num_ctx,
        is_default=row.is_default,
        enabled=row.enabled,
        remark=row.remark,
        created_at=row.created_at,
    )


@router.get("", response_model=list[LlmProviderOut])
async def list_providers(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[LlmProviderOut]:
    rows = (
        await db.execute(select(LlmProvider).order_by(LlmProvider.provider, LlmProvider.id))
    ).scalars().all()
    return [_to_out(r) for r in rows]


@router.get("/catalog", response_model=list[ModelCatalogItem])
async def get_catalog(
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[ModelCatalogItem]:
    """厂商模型目录：前端「新增模型」的厂商/模型下拉与接口地址来源。"""
    return [
        ModelCatalogItem(
            provider=e["provider"],
            api_base=e["api_base"],
            models=[m["name"] for m in e["models"]],
        )
        for e in MODEL_CATALOG
    ]


@router.get("/ollama-models")
async def list_ollama_models(
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    """查询本地 Ollama 已拉取的模型（GET /api/tags），供「新增模型」弹窗下拉展示。"""
    # Ollama 原生 API 在根路径（/api/tags），OpenAI 兼容端点才在 /v1 下
    host = _OLLAMA_API_BASE.rsplit("/v1", 1)[0]
    url = f"{host}/api/tags"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:  # noqa: BLE001 —— Ollama 不可达时向前端明确报错
        raise HTTPException(502, f"无法连接本地 Ollama：{exc}") from exc
    models = [m.get("name", "") for m in data.get("models", []) if isinstance(m, dict)]
    return {"models": [m for m in models if m]}


@router.post("", response_model=LlmProviderOut)
async def create_provider(
    payload: LlmProviderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> LlmProviderOut:
    row = LlmProvider(
        purpose=payload.purpose,
        provider=payload.provider,
        model=payload.model,
        api_base=payload.api_base,
        api_key_encrypted=encrypt_secret(payload.api_key),
        temperature=payload.temperature,
        num_ctx=payload.num_ctx,
        is_default=payload.is_default,
        enabled=payload.enabled,
        remark=payload.remark,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return _to_out(row)


@router.patch("/{provider_id}", response_model=LlmProviderOut)
async def update_provider(
    provider_id: int,
    payload: LlmProviderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> LlmProviderOut:
    row = await db.get(LlmProvider, provider_id)
    if row is None:
        raise HTTPException(404, "模型不存在")
    if payload.provider is not None:
        row.provider = payload.provider
    if payload.model is not None:
        row.model = payload.model
    if payload.api_base is not None:
        row.api_base = payload.api_base
    if payload.api_key:
        row.api_key_encrypted = encrypt_secret(payload.api_key)
    if "temperature" in payload.model_fields_set:
        row.temperature = payload.temperature
    if "num_ctx" in payload.model_fields_set:
        row.num_ctx = payload.num_ctx
    if payload.is_default is not None:
        row.is_default = payload.is_default
    if payload.enabled is not None:
        row.enabled = payload.enabled
    if payload.remark is not None:
        row.remark = payload.remark
    await db.commit()
    await db.refresh(row)
    return _to_out(row)


@router.delete("/{provider_id}", status_code=204)
async def delete_provider(
    provider_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> None:
    row = await db.get(LlmProvider, provider_id)
    if row is None:
        raise HTTPException(404, "模型不存在")
    await db.delete(row)
    await db.commit()
