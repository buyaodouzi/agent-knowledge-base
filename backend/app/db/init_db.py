"""app/db/init_db.py —— 开发期建表：按 ORM 模型创建全部表。

与 scripts/init_db.py 的分工：
- scripts/init_db.py：执行手写 DDL（backend/migrations/sql/001_schema_init.sql），
  是项目的初始结构来源，可评审、可用 mysql 客户端直接执行，变更受版本控制；
- 本文件：直接按 ORM 元数据 create_all，适合本地快速验证模型定义是否正确、
  以及模型与手写 DDL 是否一致。

两者建出的表结构等价：模型的 mapped_column(comment=...) 会被 SQLAlchemy 转成
MySQL 的列 COMMENT，所以 ORM 建表同样带字段用途说明。

注意：create_all 只创建"不存在的表"，不会修改已存在的表结构，
因此结构变更仍必须走 Alembic 迁移。

用法：
    cd backend
    python -m app.db.init_db
"""
from __future__ import annotations

import sys

from sqlalchemy import inspect

from app.db.base import Base
from app.db.session import engine

# 关键：必须导入 app.models，模型类才会被注册进 Base.metadata。
# 漏掉这一行不会报错，但表一张都建不出来。
import app.models  # noqa: F401


def create_all(verbose: bool = True) -> list:
    """创建全部表，返回本次新建的表名列表。"""
    inspector = inspect(engine)
    before = set(inspector.get_table_names())

    Base.metadata.create_all(bind=engine)

    after = set(inspect(engine).get_table_names())
    created = sorted(after - before)

    if verbose:
        total = len(Base.metadata.tables)
        print(f"ORM 元数据已注册 {total} 张表")
        if created:
            print(f"本次新建 {len(created)} 张：")
            for name in created:
                print(f"  + {name}")
        else:
            print("没有新建表（全部已存在）")
        skipped = sorted(before & set(Base.metadata.tables))
        if skipped:
            print(f"已存在、未改动 {len(skipped)} 张")
    return created


def main() -> int:
    # 先做一次连通性检查，把"连不上数据库"和"模型有问题"两类错误区分开
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
    except Exception as exc:
        print(f"[错误] 无法连接数据库：{exc}")
        print("       1) 检查 backend/.env 中的 MYSQL_* 配置")
        print("       2) 确认 MySQL 已启动：docker compose -f deploy/docker-compose.yml up -d")
        print("       3) 确认目标库已创建：python scripts/init_db.py")
        return 1

    try:
        create_all()
    except Exception as exc:
        print(f"[错误] 建表失败：{exc}")
        return 1

    print("完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
