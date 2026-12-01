"""app/db/session.py —— 异步数据库引擎与 Session 工厂。

要点：
1. Engine 模块级只创建一次并复用，自带连接池。
2. 接口层通过 FastAPI 依赖 get_db 拿会话，请求结束一定 close。
3. pool_pre_ping / pool_recycle 针对 MySQL 空闲断连的必备设置。
"""
from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

engine = create_async_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖：为每个请求提供一个会话，请求结束必定关闭。"""
    async with async_session_factory() as session:
        yield session


async def check_connection() -> bool:
    """连通性自检：供健康检查接口调用，不抛异常，只返回真假。"""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


async def dispose_engine() -> None:
    """关闭连接池。"""
    await engine.dispose()
