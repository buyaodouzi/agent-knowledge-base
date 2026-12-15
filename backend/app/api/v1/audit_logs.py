"""app/api/v1/audit_logs.py —— 审计日志查询：高危操作留痕（容器管理等），仅系统管理员可查。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import AuditLog, UserLogin

router = APIRouter()


class AuditLogOut(BaseModel):
    id: int
    operator_id: int | None
    operator_name: str = ""
    action: str
    target_user_id: str | None
    detail: str | None
    created_at: datetime


class AuditLogListOut(BaseModel):
    items: list[AuditLogOut]
    total: int
    page: int
    page_size: int


def _parse_dt(s: str, end: bool = False) -> datetime:
    """解析日期过滤：仅日期（YYYY-MM-DD）时，起止补 00:00:00 / 23:59:59。"""
    s = s.strip()
    if len(s) == 10:
        return datetime.fromisoformat(s + ("T23:59:59" if end else "T00:00:00"))
    return datetime.fromisoformat(s)


@router.get("", response_model=AuditLogListOut)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str | None = Query(None, description="操作类型，模糊匹配（如 container.）"),
    operator: str | None = Query(None, description="操作人用户名，模糊匹配"),
    target_user_id: str | None = Query(None, description="操作对象（用户 ID），模糊匹配"),
    start: str | None = Query(None, description="起始时间（YYYY-MM-DD 或完整 ISO 时间）"),
    end: str | None = Query(None, description="结束时间（YYYY-MM-DD 或完整 ISO 时间）"),
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> AuditLogListOut:
    conditions = []
    if action:
        conditions.append(AuditLog.action.like(f"%{action}%"))
    if target_user_id:
        conditions.append(AuditLog.target_user_id.like(f"%{target_user_id}%"))
    if start:
        conditions.append(AuditLog.created_at >= _parse_dt(start))
    if end:
        conditions.append(AuditLog.created_at <= _parse_dt(end, end=True))

    base = select(AuditLog)
    count_stmt = select(func.count()).select_from(AuditLog)
    if operator:
        base = base.join(UserLogin, UserLogin.id == AuditLog.operator_id)
        count_stmt = count_stmt.join(UserLogin, UserLogin.id == AuditLog.operator_id)
        conditions.append(UserLogin.username.like(f"%{operator}%"))

    for c in conditions:
        base = base.where(c)
        count_stmt = count_stmt.where(c)

    total = (await db.execute(count_stmt)).scalar_one()
    rows = (
        await db.execute(
            base.order_by(AuditLog.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    # 批量取操作人用户名（operator_id 可能为 NULL：账号已注销时 SET NULL）
    op_ids = {r.operator_id for r in rows if r.operator_id}
    op_map: dict[int, str] = {}
    if op_ids:
        users = (
            await db.execute(select(UserLogin).where(UserLogin.id.in_(op_ids)))
        ).scalars().all()
        op_map = {u.id: u.username for u in users}

    return AuditLogListOut(
        items=[
            AuditLogOut(
                id=r.id,
                operator_id=r.operator_id,
                operator_name=op_map.get(r.operator_id, ""),
                action=r.action,
                target_user_id=r.target_user_id,
                detail=r.detail,
                created_at=r.created_at,
            )
            for r in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
    )
