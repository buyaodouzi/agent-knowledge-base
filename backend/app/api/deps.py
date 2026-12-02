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
from app.models import UserLogin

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
