"""app/api/deps.py —— 鉴权依赖：解析 JWT 或服务间密钥。"""
from __future__ import annotations

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import UserLogin

bearer = HTTPBearer(auto_error=False)


async def get_current_admin_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> UserLogin:
    """返回当前登录用户；支持 JWT 与 service_api_key（服务间调用）两种方式。"""
    if credentials is None:
        # 兼容期：未登录时返回默认管理员；前端登录页接入后改为强制 401
        admin = (
            await db.execute(select(UserLogin).order_by(UserLogin.id).limit(1))
        ).scalar_one_or_none()
        if admin is None:
            raise HTTPException(401, "系统账号不存在")
        return admin

    token = credentials.credentials

    # 服务间调用：AI Platform 转发时携带 service_api_key，映射为管理员
    if settings.service_api_key and token == settings.service_api_key:
        admin = (
            await db.execute(select(UserLogin).order_by(UserLogin.id).limit(1))
        ).scalar_one_or_none()
        if admin is None:
            raise HTTPException(401, "系统账号不存在")
        return admin

    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(401, "令牌无效或已过期")

    user = await db.get(UserLogin, int(payload.get("sub", 0)))
    if user is None:
        raise HTTPException(401, "用户不存在")
    return user
