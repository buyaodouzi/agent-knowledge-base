"""app/db/session.py —— 数据库引擎与 Session 工厂。

要点：
1. Engine 在模块级只创建一次并被复用。SQLAlchemy 的 Engine 自带连接池，
   每次请求新建 Engine 会不断创建连接池、最终耗尽 MySQL 连接数。
2. 接口层通过 FastAPI 依赖 get_db 拿会话，保证请求结束一定 close，异常时回滚。
3. pool_pre_ping 与 pool_recycle 是针对 MySQL 的必备设置：MySQL 默认 8 小时
   断开空闲连接，不加这两项就会在闲置一夜后报 "MySQL server has gone away"。

用法（接口层）：
    from fastapi import Depends
    from sqlalchemy.orm import Session
    from app.db.session import get_db

    @router.get("/documents")
    def list_documents(db: Session = Depends(get_db)):
        ...
"""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_pre_ping=True,  # 取用连接前先 ping，自动重建被 MySQL 断掉的死连接
    pool_recycle=3600,  # 连接最长存活 1 小时，主动回收，避开 wait_timeout
    pool_size=5,  # 常驻连接数
    max_overflow=10,  # 峰值允许额外创建的连接数
    pool_timeout=30,  # 等待可用连接的超时秒数，超时抛错而不是无限等待
    future=True,  # 使用 SQLAlchemy 2.0 行为
)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,  # 查询前不自动 flush，避免调试时看到意外的 UPDATE
    autocommit=False,  # 一切事务显式提交，符合 SQLAlchemy 2.0 约定
    expire_on_commit=False,  # 提交后对象仍可读，接口可以直接返回 ORM 对象而不触发额外查询
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：为每个请求提供一个会话，请求结束必定关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_connection() -> bool:
    """连通性自检：供健康检查接口或启动脚本调用，不抛异常，只返回真假。"""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def dispose_engine() -> None:
    """关闭连接池。应用优雅退出或测试结束后调用，避免残留连接。"""
    engine.dispose()
