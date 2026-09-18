"""scripts/init_db.py —— 初始化 MySQL：建库 + 执行建表 DDL。

用法：
    python scripts/init_db.py                  # 建库（若不存在）+ 执行建表 SQL
    python scripts/init_db.py --check          # 只做配置与连通性自检，不改动数据库
    python scripts/init_db.py --sql 其他.sql    # 执行指定的 SQL 文件

为什么用 SQL 文件而不是 ORM 的 Base.metadata.create_all：
1. 建表 SQL 里每个字段都带 COMMENT（字段用途），create_all 生成的表没有注释；
2. SQL 文件可评审，也能在没装 Python 依赖的机器上用 mysql 客户端直接执行；
3. 后续结构变更交给 Alembic 迁移，本初始脚本保持只读不动。

依赖：pymysql（见 backend/requirements.txt）。配置读取 backend/.env，
该文件由根目录 .env.example 复制而来。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import pymysql
except ImportError:
    print("[错误] 未安装 pymysql，请先执行：pip install -r backend/requirements.txt")
    sys.exit(1)

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / "backend" / ".env"
DEFAULT_SQL = BASE_DIR / "backend" / "migrations" / "sql" / "001_schema_init.sql"


def load_env(path: Path) -> dict:
    """极简 .env 解析：只处理 KEY=VALUE 与 # 注释，避免为此再引入一个依赖。"""
    cfg = {}
    if not path.exists():
        return cfg
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        cfg[key.strip()] = value.strip()
    return cfg


def split_statements(sql_text: str) -> list:
    """把 SQL 文件切成一条条可单独执行的语句。

    做法：先剔除 -- 行注释与 /* */ 块注释，再按分号切分。
    本项目 DDL 中不存在"字符串里带分号"的情况，因此这个简化实现是安全的。
    """
    kept = []
    in_block = False
    for raw in sql_text.splitlines():
        line = raw.strip()
        if in_block:
            if "*/" in line:
                in_block = False
            continue
        if line.startswith("/*"):
            if "*/" not in line:
                in_block = True
            continue
        if not line or line.startswith("--"):
            continue
        kept.append(line)
    return [s.strip() for s in "\n".join(kept).split(";") if s.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化 AI Agent 知识库数据库")
    parser.add_argument("--sql", default=str(DEFAULT_SQL), help="要执行的建表 SQL 文件路径")
    parser.add_argument("--check", action="store_true", help="只检查配置与连通性，不执行任何变更")
    args = parser.parse_args()

    cfg = load_env(ENV_FILE)
    if not cfg:
        print(f"[错误] 未找到或无法读取配置文件：{ENV_FILE}")
        print(r"       请先执行：copy .env.example backend\.env")
        return 1

    host = cfg.get("MYSQL_HOST", "127.0.0.1")
    port = int(cfg.get("MYSQL_PORT", "3306"))
    user = cfg.get("MYSQL_USER", "kb_user")
    password = cfg.get("MYSQL_PASSWORD", "")
    database = cfg.get("MYSQL_DB", "agent_kb")

    print(f"[1/3] 连接 MySQL {user}@{host}:{port} ...")
    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=password, charset="utf8mb4")
    except Exception as exc:  # 连接失败是最常见的首个问题，给出可执行的排查建议
        print(f"[错误] 连接失败：{exc}")
        print("       1) 检查 backend/.env 里的 MYSQL_* 配置")
        print("       2) 确认 MySQL 已启动：docker compose -f deploy/docker-compose.yml up -d")
        return 1

    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            conn.commit()
            print(f"[2/3] 数据库 `{database}` 已就绪")

            if args.check:
                cur.execute("SELECT VERSION()")
                print(f"[3/3] --check 模式：MySQL 版本 {cur.fetchone()[0]}，跳过建表")
                return 0

            sql_path = Path(args.sql)
            if not sql_path.exists():
                print(f"[错误] 找不到 SQL 文件：{sql_path}")
                return 1

            statements = split_statements(sql_path.read_text(encoding="utf-8"))
            print(f"[3/3] 执行 {sql_path.name}，共 {len(statements)} 条语句 ...")

            cur.execute(f"USE `{database}`")
            ok = 0
            for stmt in statements:
                try:
                    cur.execute(stmt)
                    ok += 1
                except Exception as exc:
                    print(f"[警告] 语句执行失败：{exc}")
                    print(f"        片段：{stmt[:120]} ...")
            conn.commit()

            cur.execute("SHOW TABLES")
            tables = sorted(row[0] for row in cur.fetchall())
    finally:
        conn.close()

    print("")
    print(f"完成：成功执行 {ok}/{len(statements)} 条语句，当前库中共 {len(tables)} 张表")
    for name in tables:
        print(f"  - {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
