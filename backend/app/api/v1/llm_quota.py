"""app/api/v1/llm_quota.py —— 用户 LLM 额度管理：列表 + 设置（upsert）。"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.model_catalog import POINTS_PER_YUAN, get_model_price
from app.core.security import decrypt_secret
from app.db.session import get_db
from app.models import LlmProvider, LlmUsageLog, RechargeLog, SystemConfig, UserInfo, UserLogin, UserModel, UserQuota
from app.schemas.admin import ModelConfigOut, QuotaCheckOut, QuotaConsumeIn, QuotaConsumeOut, QuotaItemOut, QuotaPoolIn, QuotaPoolOut, QuotaUpsert, RechargeIn, RechargeOut, UsageItemOut, UsageRecordIn

router = APIRouter()


async def _quota_item(db: AsyncSession, q: UserQuota) -> QuotaItemOut:
    login = await db.get(UserLogin, q.user_id)
    info = await db.get(UserInfo, q.user_id)
    models = (
        await db.execute(
            select(LlmProvider)
            .join(UserModel, UserModel.llm_provider_id == LlmProvider.id)
            .where(UserModel.user_id == q.user_id)
            .order_by(LlmProvider.id)
        )
    ).scalars().all()
    username = login.username if login else ""
    return QuotaItemOut(
        user_id=q.user_id,
        username=username,
        name=(info.nickname if info and info.nickname else username),
        models=[m.model for m in models],
        model_ids=[m.id for m in models],
        quota_tokens=q.quota_tokens,
        used_tokens=q.used_tokens,
        quota_points=float(q.quota_points or 0),
        used_points=float(q.used_points or 0),
        enabled=q.enabled,
    )


@router.get("", response_model=list[QuotaItemOut])
async def list_quota(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[QuotaItemOut]:
    quotas = (
        await db.execute(select(UserQuota).order_by(UserQuota.user_id))
    ).scalars().all()
    return [await _quota_item(db, q) for q in quotas]


QUOTA_POOL_KEY = "llm_total_quota"
DEFAULT_TOTAL_QUOTA = 50000


@router.get("/pool", response_model=QuotaPoolOut)
async def get_quota_pool(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> QuotaPoolOut:
    row = (
        await db.execute(select(SystemConfig).where(SystemConfig.config_key == QUOTA_POOL_KEY))
    ).scalar_one_or_none()
    total = int(row.config_value) if row else DEFAULT_TOTAL_QUOTA
    return QuotaPoolOut(total_quota=total)


@router.put("/pool", response_model=QuotaPoolOut)
async def set_quota_pool(
    payload: QuotaPoolIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> QuotaPoolOut:
    row = (
        await db.execute(select(SystemConfig).where(SystemConfig.config_key == QUOTA_POOL_KEY))
    ).scalar_one_or_none()
    if row is None:
        row = SystemConfig(config_key=QUOTA_POOL_KEY, config_value=str(payload.total_quota))
        db.add(row)
    else:
        row.config_value = str(payload.total_quota)
    await db.commit()
    return QuotaPoolOut(total_quota=payload.total_quota)


@router.get("/usage", response_model=list[UsageItemOut])
async def query_usage(
    user_id: int,
    start: datetime | None = None,
    end: datetime | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[UsageItemOut]:
    """按模型聚合查询某用户的用量（可选时间范围 start/end）。"""
    stmt = (
        select(
            LlmUsageLog.llm_provider_id,
            LlmProvider.model,
            func.sum(LlmUsageLog.prompt_tokens),
            func.sum(LlmUsageLog.completion_tokens),
            func.sum(LlmUsageLog.total_tokens),
            func.sum(LlmUsageLog.points),
            func.count(),
        )
        .join(LlmProvider, LlmProvider.id == LlmUsageLog.llm_provider_id)
        .where(LlmUsageLog.user_id == user_id)
    )
    if start is not None:
        stmt = stmt.where(LlmUsageLog.created_at >= start)
    if end is not None:
        stmt = stmt.where(LlmUsageLog.created_at < end)
    stmt = stmt.group_by(LlmUsageLog.llm_provider_id, LlmProvider.model)
    rows = (await db.execute(stmt)).all()
    return [
        UsageItemOut(
            model_id=model_id,
            model=model,
            prompt_tokens=int(p or 0),
            completion_tokens=int(c or 0),
            total_tokens=int(t or 0),
            count=int(cnt or 0),
            points=float(pts or 0),
        )
        for model_id, model, p, c, t, pts, cnt in rows
    ]


@router.post("/usage")
async def record_usage(
    payload: UsageRecordIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    """记录一次用量并扣减用户已用额度（供助手平台上报）。"""
    if await db.get(UserLogin, payload.user_id) is None:
        raise HTTPException(404, "用户不存在")
    if await db.get(LlmProvider, payload.llm_provider_id) is None:
        raise HTTPException(400, "模型不存在")
    total = payload.total_tokens if payload.total_tokens is not None else (
        (payload.prompt_tokens or 0) + (payload.completion_tokens or 0)
    )
    db.add(
        LlmUsageLog(
            user_id=payload.user_id,
            llm_provider_id=payload.llm_provider_id,
            prompt_tokens=payload.prompt_tokens or 0,
            completion_tokens=payload.completion_tokens or 0,
            total_tokens=total,
        )
    )
    q = await db.get(UserQuota, payload.user_id)
    if q is None:
        q = UserQuota(user_id=payload.user_id, quota_tokens=0)
        db.add(q)
    q.used_tokens = (q.used_tokens or 0) + total
    await db.commit()
    return {"ok": True}


@router.get("/check", response_model=QuotaCheckOut)
async def check_quota(
    username: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> QuotaCheckOut:
    """服务间接口：校验某用户是否还有剩余额度。"""
    login = (
        await db.execute(select(UserLogin).where(UserLogin.username == username))
    ).scalar_one_or_none()
    if login is None:
        raise HTTPException(404, "用户不存在")
    q = await db.get(UserQuota, login.id)
    if q is None or (q.quota_points or 0) == 0:
        return QuotaCheckOut(allowed=True, remaining=None)
    remaining = max(float((q.quota_points or 0) - (q.used_points or 0)), 0)
    return QuotaCheckOut(allowed=remaining > 0, remaining=remaining)


def _compute_charge(
    provider: str | None, model: str, prompt_tokens: int, completion_tokens: int
) -> tuple[Decimal, bool]:
    """返回 (points, is_ollama)。T1.10：本地 Ollama 不产生费用，只记用量不扣额度。"""
    is_ollama = (provider or "").lower() == "ollama"
    if is_ollama:
        return Decimal("0"), True
    price = get_model_price(model)
    if price is None:
        raise HTTPException(400, "模型价格未配置")
    input_price, output_price = price
    points = (
        Decimal(prompt_tokens) / 1_000_000 * input_price
        + Decimal(completion_tokens) / 1_000_000 * output_price
    ) * POINTS_PER_YUAN
    return points.quantize(Decimal("0.0001")), False


@router.post("/consume", response_model=QuotaConsumeOut)
async def consume_quota(
    payload: QuotaConsumeIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> QuotaConsumeOut:
    """服务间接口：按 username + 模型名 上报用量并扣减额度（原子）。"""
    login = (
        await db.execute(select(UserLogin).where(UserLogin.username == payload.username))
    ).scalar_one_or_none()
    if login is None:
        raise HTTPException(404, "用户不存在")
    model_row = (
        await db.execute(
            select(LlmProvider).where(LlmProvider.model == payload.model).order_by(LlmProvider.id)
        )
    ).scalars().first()
    if model_row is None:
        raise HTTPException(404, "模型不存在")
    total = (payload.prompt_tokens or 0) + (payload.completion_tokens or 0)
    points, is_ollama = _compute_charge(
        model_row.provider, payload.model, payload.prompt_tokens or 0, payload.completion_tokens or 0
    )
    q = await db.get(UserQuota, login.id)
    if q is None:
        q = UserQuota(user_id=login.id, quota_tokens=0)
        db.add(q)
    if not is_ollama and (q.quota_points or 0) > 0 and (q.used_points or 0) + points > q.quota_points:
        raise HTTPException(402, "额度不足")
    db.add(
        LlmUsageLog(
            user_id=login.id,
            llm_provider_id=model_row.id,
            prompt_tokens=payload.prompt_tokens or 0,
            completion_tokens=payload.completion_tokens or 0,
            total_tokens=total,
            points=points,
        )
    )
    q.used_points = (q.used_points or 0) + points
    await db.commit()
    remaining = (
        float((q.quota_points or 0) - q.used_points) if (q.quota_points or 0) > 0 else None
    )
    return QuotaConsumeOut(ok=True, remaining=remaining, points=float(points))


@router.get("/models", response_model=list[str])
async def get_user_models(
    username: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[str]:
    """服务间接口：返回某用户已启用且已配置的模型名列表。"""
    login = (
        await db.execute(select(UserLogin).where(UserLogin.username == username))
    ).scalar_one_or_none()
    if login is None:
        raise HTTPException(404, "用户不存在")
    rows = (
        await db.execute(
            select(LlmProvider.model)
            .join(UserModel, UserModel.llm_provider_id == LlmProvider.id)
            .where(UserModel.user_id == login.id, LlmProvider.enabled == 1)
            .order_by(LlmProvider.id)
        )
    ).scalars().all()
    return list(rows)


@router.post("/recharge", response_model=RechargeOut)
async def recharge(
    payload: RechargeIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> RechargeOut:
    """金额充值：金额(元) × 100 = 积分，累加到用户额度。"""
    if await db.get(UserLogin, payload.user_id) is None:
        raise HTTPException(404, "用户不存在")
    if payload.amount_yuan <= 0:
        raise HTTPException(400, "充值金额必须大于 0")
    points = (Decimal(str(payload.amount_yuan)) * POINTS_PER_YUAN).quantize(Decimal("0.0001"))
    q = await db.get(UserQuota, payload.user_id)
    if q is None:
        q = UserQuota(user_id=payload.user_id, quota_tokens=0)
        db.add(q)
    q.quota_points = (q.quota_points or 0) + points
    db.add(
        RechargeLog(
            user_id=payload.user_id,
            amount_yuan=Decimal(str(payload.amount_yuan)),
            points=points,
            operator_id=current_user.id,
        )
    )
    await db.commit()
    return RechargeOut(
        ok=True,
        points=float(points),
        quota_points=float(q.quota_points),
        used_points=float(q.used_points or 0),
    )


@router.get("/model-config", response_model=ModelConfigOut)
async def get_model_config(
    username: str,
    model: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> ModelConfigOut:
    """服务间接口：返回某模型可用的 base_url 与解密后的 api_key（供助手平台调用）。"""
    login = (
        await db.execute(select(UserLogin).where(UserLogin.username == username))
    ).scalar_one_or_none()
    if login is None:
        raise HTTPException(404, "用户不存在")
    row = (
        await db.execute(
            select(LlmProvider)
            .where(LlmProvider.model == model, LlmProvider.enabled == 1)
            .order_by(LlmProvider.id)
        )
    ).scalars().first()
    if row is None:
        raise HTTPException(404, "模型不存在或未启用")
    assigned = (
        await db.execute(
            select(UserModel).where(
                UserModel.user_id == login.id, UserModel.llm_provider_id == row.id
            )
        )
    ).scalar_one_or_none()
    if assigned is None:
        raise HTTPException(403, "该用户未分配此模型")
    return ModelConfigOut(
        provider=row.provider,
        model=row.model,
        api_base=row.api_base or "",
        api_key=decrypt_secret(row.api_key_encrypted) or "",
    )


@router.put("/{user_id}", response_model=QuotaItemOut)
async def upsert_quota(
    user_id: int,
    payload: QuotaUpsert,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> QuotaItemOut:
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    for mid in payload.model_ids:
        if await db.get(LlmProvider, mid) is None:
            raise HTTPException(400, f"模型 {mid} 不存在")
    q = await db.get(UserQuota, user_id)
    if q is None:
        q = UserQuota(user_id=user_id)
        db.add(q)
    q.quota_tokens = payload.quota_tokens
    q.quota_points = payload.quota_points
    q.enabled = payload.enabled
    await db.flush()
    await db.execute(delete(UserModel).where(UserModel.user_id == user_id))
    for mid in payload.model_ids:
        db.add(UserModel(user_id=user_id, llm_provider_id=mid))
    await db.commit()
    q = await db.get(UserQuota, user_id)
    return await _quota_item(db, q)
