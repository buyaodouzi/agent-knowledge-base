"""应用入口：创建 FastAPI 实例、注册路由、健康检查。

管理后台后端：提供用户/角色/权限/skill/mcp/插件管理接口。
"""
from __future__ import annotations

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.session import check_connection

app = FastAPI(title=settings.app_name)

app.include_router(api_router, prefix=settings.api_prefix)


@app.get("/")
def root() -> dict:
    return {
        "service": settings.app_name,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health() -> dict:
    """健康检查：返回服务与数据库连通状态。"""
    db_ok = await check_connection()
    return {
        "status": "ok",
        "service": settings.app_name,
        "database": "ok" if db_ok else "unavailable",
    }
