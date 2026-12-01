"""app/api/v1/auth.py —— 登录接口。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models import UserCredential, UserLogin

router = APIRouter()


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str


@router.post("/login", response_model=LoginResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> LoginResponse:
    user = (
        await db.execute(select(UserLogin).where(UserLogin.username == payload.username))
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(401, "用户名或密码错误")

    cred = await db.get(UserCredential, user.id)
    if cred is None or not cred.password_hash:
        raise HTTPException(401, "账号未设置密码")

    if not verify_password(payload.password, cred.password_hash):
        raise HTTPException(401, "用户名或密码错误")

    token = create_access_token(user.id, user.username)
    return LoginResponse(access_token=token, user_id=user.id, username=user.username)
