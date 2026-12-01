"""app/api/v1/roles.py —— 角色管理接口：列表、新增、编辑、删除、启用禁用（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Permission, Role, RolePermission, UserLogin, UserRole
from app.schemas.admin import RoleCreate, RoleOut, RoleUpdate

router = APIRouter()


async def _list_roles(db: AsyncSession) -> list[RoleOut]:
    rows = (await db.execute(select(Role).order_by(Role.id))).scalars().all()
    result = []
    for r in rows:
        permission_ids = [
            rp.permission_id
            for rp in (await db.execute(select(RolePermission).where(RolePermission.role_id == r.id))).scalars()
        ]
        user_ids = [
            ur.user_id
            for ur in (await db.execute(select(UserRole).where(UserRole.role_id == r.id))).scalars()
        ]
        result.append(
            RoleOut(
                id=r.id,
                name=r.name,
                permission_ids=permission_ids,
                user_ids=user_ids,
                is_active=bool(r.is_active),
                is_system=bool(r.is_system),
            )
        )
    return result


@router.get("", response_model=list[RoleOut])
async def list_roles(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[RoleOut]:
    return await _list_roles(db)


@router.post("", response_model=RoleOut)
async def create_role(payload: RoleCreate, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> RoleOut:
    role = Role(code="", name=payload.name, scope=0, is_system=0, is_active=1)
    db.add(role)
    await db.commit()
    await db.refresh(role)
    role.code = f"role_{role.id}"
    await db.commit()
    roles = await _list_roles(db)
    return next((r for r in roles if r.id == role.id), roles[0])


@router.patch("/{role_id}", response_model=RoleOut)
async def update_role(role_id: int, payload: RoleUpdate, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> RoleOut:
    role = await db.get(Role, role_id)
    if role is None:
        raise HTTPException(404, "角色不存在")
    if payload.name is not None:
        role.name = payload.name
    if payload.permission_ids is not None:
        for pid in payload.permission_ids:
            if await db.get(Permission, pid) is None:
                raise HTTPException(400, f"权限 {pid} 不存在")
        await db.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
        for pid in payload.permission_ids:
            db.add(RolePermission(role_id=role_id, permission_id=pid))
    await db.commit()
    roles = await _list_roles(db)
    return next((r for r in roles if r.id == role_id), roles[0])


@router.patch("/{role_id}/status", response_model=RoleOut)
async def toggle_role_status(role_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> RoleOut:
    role = await db.get(Role, role_id)
    if role is None:
        raise HTTPException(404, "角色不存在")
    role.is_active = 0 if role.is_active else 1
    await db.commit()
    roles = await _list_roles(db)
    return next((r for r in roles if r.id == role_id), roles[0])


@router.delete("/{role_id}", status_code=204)
async def delete_role(role_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> None:
    role = await db.get(Role, role_id)
    if role is None:
        raise HTTPException(404, "角色不存在")
    if role.is_system:
        raise HTTPException(400, "内置角色不可删除")
    await db.delete(role)
    await db.commit()
