"""app/api/deps.py —— 鉴权依赖：解析 JWT 或服务间密钥。

安全约定：**未提供凭证一律 401**，不存在「回落默认管理员」的兼容分支。
内部接口（供助手平台转发）使用独立的 service_api_key，与用户 JWT 分离。
"""
from __future__ import annotations

import hmac

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import Permission, Role, RolePermission, UserLogin, UserRole

bearer = HTTPBearer(auto_error=False)


async def _service_account(db: AsyncSession) -> UserLogin:
    """服务间调用（助手平台转发）映射到的管理员账号。"""
    admin = (
        await db.execute(select(UserLogin).order_by(UserLogin.id).limit(1))
    ).scalar_one_or_none()
    if admin is None:
        raise HTTPException(401, "系统账号不存在")
    return admin


async def get_current_admin_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> UserLogin:
    """返回当前登录用户。支持两种凭证：JWT（用户）与 service_api_key（服务间调用）。"""
    if credentials is None:
        raise HTTPException(401, "未提供认证信息")

    token = credentials.credentials

    # 服务间调用：常量时间比较，避免时序侧信道
    if settings.service_api_key and hmac.compare_digest(
        token.encode("utf-8"), settings.service_api_key.encode("utf-8")
    ):
        return await _service_account(db)

    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(401, "令牌无效或已过期")

    user = await db.get(UserLogin, int(payload.get("sub", 0)))
    if user is None:
        raise HTTPException(401, "用户不存在")
    return user


async def get_user_roles(db: AsyncSession, user_id: int) -> set[str]:
    """查用户全部角色 code（sys_admin / operator / user）。"""
    rows = (
        await db.execute(
            select(Role.code)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id, Role.is_active == 1)
        )
    ).scalars().all()
    return set(rows)


async def get_user_permissions(db: AsyncSession, user_id: int) -> set[str]:
    """查用户全部权限点 code（管理员默认全权限，运营有 skill/mcp/文档，普通用户无）。"""
    rows = (
        await db.execute(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .where(UserRole.user_id == user_id, Permission.is_active == 1)
        )
    ).scalars().all()
    return set(rows)


async def require_admin(
    current_user: UserLogin = Depends(get_current_admin_user),
    db: AsyncSession = Depends(get_db),
) -> UserLogin:
    """仅系统管理员（或系统账号）可访问。用于最危险的操作收口。"""
    if current_user.user_type == 2:  # 系统账号（程序调用）
        return current_user
    roles = await get_user_roles(db, current_user.id)
    if "sys_admin" not in roles:
        raise HTTPException(403, "仅系统管理员可执行此操作")
    return current_user


def require_permission(code: str):
    """要求用户持有指定权限点；管理员 / 系统账号 / 固定白名单用户名直接放行。

    用工厂函数返回依赖，是因为权限点 code 在声明路由时即固定，
    每个端点绑定不同 code（如 Skill 管理 perm_4、MCP 管理 perm_5）。
    """

    async def _dep(
        current_user: UserLogin = Depends(get_current_admin_user),
        db: AsyncSession = Depends(get_db),
    ) -> UserLogin:
        if current_user.user_type == 2:  # 系统账号（服务间调用）
            return current_user
        roles = await get_user_roles(db, current_user.id)
        if "sys_admin" in roles:
            return current_user
        # 固定用户名白名单（「管理员或固定用户」口径的第二种）
        if current_user.username in settings.privileged_usernames:
            return current_user
        perms = await get_user_permissions(db, current_user.id)
        if code not in perms:
            raise HTTPException(403, f"缺少权限：{code}")
        return current_user

    return _dep
