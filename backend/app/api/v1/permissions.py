"""app/api/v1/permissions.py —— 权限管理接口：列表、新增、启用禁用（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Permission, RolePermission, UserLogin
from app.schemas.admin import PermissionCreate, PermissionOut

router = APIRouter()


async def _list_permissions(db: AsyncSession) -> list[PermissionOut]:
    rows = (await db.execute(select(Permission).order_by(Permission.id))).scalars().all()
    result = []
    for p in rows:
        role_ids = [
            rp.role_id
            for rp in (await db.execute(select(RolePermission).where(RolePermission.permission_id == p.id))).scalars()
        ]
        result.append(
            PermissionOut(id=p.id, name=p.name, role_ids=role_ids, is_active=bool(p.is_active))
        )
    return result


@router.get("", response_model=list[PermissionOut])
async def list_permissions(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[PermissionOut]:
    return await _list_permissions(db)


@router.post("", response_model=PermissionOut)
async def create_permission(payload: PermissionCreate, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> PermissionOut:
    perm = Permission(code="", name=payload.name, module="admin", action="manage", is_active=1)
    db.add(perm)
    await db.commit()
    await db.refresh(perm)
    perm.code = f"perm_{perm.id}"
    await db.commit()
    perms = await _list_permissions(db)
    return next((p for p in perms if p.id == perm.id), perms[0])


@router.patch("/{permission_id}/status", response_model=PermissionOut)
async def toggle_permission_status(permission_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> PermissionOut:
    perm = await db.get(Permission, permission_id)
    if perm is None:
        raise HTTPException(404, "权限不存在")
    perm.is_active = 0 if perm.is_active else 1
    await db.commit()
    perms = await _list_permissions(db)
    return next((p for p in perms if p.id == permission_id), perms[0])
