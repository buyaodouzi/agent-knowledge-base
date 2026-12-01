"""app/api/v1/users.py —— 用户管理接口：列表、启用禁用、更改角色（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Role, UserInfo, UserLogin, UserPlatform, UserRole
from app.schemas.admin import UserOut

router = APIRouter()


async def _list_users(db: AsyncSession) -> list[UserOut]:
    rows = (await db.execute(select(UserLogin).order_by(UserLogin.id))).scalars().all()
    result = []
    for u in rows:
        info = await db.get(UserInfo, u.id)
        platform = await db.get(UserPlatform, u.id)
        role_ids = [
            r.role_id
            for r in (await db.execute(select(UserRole).where(UserRole.user_id == u.id))).scalars()
        ]
        result.append(
            UserOut(
                id=u.id,
                username=u.username,
                name=(info.nickname if info and info.nickname else u.username),
                email=info.email if info else None,
                role_ids=role_ids,
                is_active=(platform.status == 1 if platform else True),
            )
        )
    return result


@router.get("", response_model=list[UserOut])
async def list_users(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[UserOut]:
    return await _list_users(db)


@router.patch("/{user_id}/status", response_model=UserOut)
async def toggle_user_status(user_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> UserOut:
    platform = await db.get(UserPlatform, user_id)
    if platform is None:
        raise HTTPException(404, "用户不存在")
    platform.status = 0 if platform.status == 1 else 1
    await db.commit()
    users = await _list_users(db)
    return next((u for u in users if u.id == user_id), users[0])


@router.patch("/{user_id}/roles", response_model=UserOut)
async def update_user_roles(user_id: int, role_ids: list[int], db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> UserOut:
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    for rid in role_ids:
        if await db.get(Role, rid) is None:
            raise HTTPException(400, f"角色 {rid} 不存在")
    await db.execute(delete(UserRole).where(UserRole.user_id == user_id))
    for rid in role_ids:
        db.add(UserRole(user_id=user_id, role_id=rid))
    await db.commit()
    users = await _list_users(db)
    return next((u for u in users if u.id == user_id), users[0])
