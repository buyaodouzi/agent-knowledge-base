"""只读数据库 MCP 服务器（NL2SQL / 数据问答底座）。

只暴露读操作，写操作（INSERT/UPDATE/DELETE/DDL）在 run_query 层被硬编码拒绝，
从物理上不可能改数据。

连接信息从环境变量读取（MCP 注册时在 env 配置）：
    MYSQL_HOST      默认 mysql
    MYSQL_PORT      默认 3306
    MYSQL_USER      默认 kb_user
    MYSQL_PASSWORD  默认空（生产必填）
    MYSQL_DATABASE  默认 agent_kb
    MCP_TRANSPORT   默认 stdio（也可 streamable-http）
    MCP_HOST        streamable-http 监听地址（默认 127.0.0.1）
    MCP_PORT        streamable-http 监听端口（默认 8000）

生产建议：用只授予 SELECT 权限的专用数据库账号，作为第二道防线。
"""
from __future__ import annotations

import json
import os
import re

import pymysql
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "db-readonly",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8000")),
)

# 单次查询最多返回行数 / 结果序列化上限（防大结果撑爆上下文）
_MAX_ROWS = 100
_MAX_RESULT_CHARS = 16000

# 禁止关键字（词边界匹配；只读红线）
_FORBIDDEN = (
    "insert", "update", "delete", "drop", "alter", "create", "truncate",
    "rename", "replace", "grant", "revoke", "call", "execute", "load",
    "lock", "unlock", "begin", "commit", "rollback", "savepoint",
    "outfile", "dumpfile", "set", "use",
)


def _strip_comments(sql: str) -> str:
    """去掉 SQL 注释（防注释夹带关键字的误判）。"""
    s = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    s = re.sub(r"--[^\n]*", " ", s)
    s = re.sub(r"#[^\n]*", " ", s)
    return s


def validate_select(sql: str) -> str:
    """校验并规范化：只允许单条 SELECT，拒绝一切写/锁/文件操作。"""
    s = (sql or "").strip()
    if not s:
        raise ValueError("查询不能为空")
    stripped = _strip_comments(s)
    if not stripped.lstrip().lower().startswith("select"):
        raise ValueError("只允许 SELECT 查询")
    # 拒绝多语句（去掉末尾分号后，中间不应再有分号）
    if ";" in stripped.rstrip().rstrip(";").rstrip():
        raise ValueError("不支持多语句")
    lower = stripped.lower()
    for kw in _FORBIDDEN:
        if re.search(rf"\b{re.escape(kw)}\b", lower):
            raise ValueError(f"查询含禁止关键字：{kw}")
    return s


def _connect():
    return pymysql.connect(
        host=os.getenv("MYSQL_HOST", "mysql"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "kb_user"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "agent_kb"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=5,
        read_timeout=10,
    )


def _truncate(text: str) -> str:
    return text if len(text) <= _MAX_RESULT_CHARS else text[:_MAX_RESULT_CHARS] + "\n...(已截断)"


@mcp.tool()
def list_tables() -> str:
    """列出当前数据库的所有表名。"""
    conn = _connect()
    try:
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES")
            rows = cur.fetchall()
    finally:
        conn.close()
    tables = [next(iter(r.values())) for r in rows]
    return json.dumps({"tables": tables}, ensure_ascii=False, default=str)


@mcp.tool()
def describe_table(table: str) -> str:
    """查看某张表的结构（列名/类型/是否可空/键/默认值/注释）。参数 table 为表名。"""
    if not (table or "").strip():
        raise ValueError("表名不能为空")
    conn = _connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY, "
                "COLUMN_DEFAULT, COLUMN_COMMENT "
                "FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s "
                "ORDER BY ORDINAL_POSITION",
                (table.strip(),),
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    return json.dumps({"table": table, "columns": rows}, ensure_ascii=False, default=str)


@mcp.tool()
def run_query(query: str, limit: int = 100) -> str:
    """执行一条只读 SELECT 查询并返回结果（最多返回 limit 行，默认 100）。"""
    sql = validate_select(query)
    limit = max(1, min(int(limit), _MAX_ROWS))
    # 无 LIMIT 时强制加，防大结果
    if not re.search(r"\blimit\s+\d+", sql.lower()):
        sql = sql.rstrip().rstrip(";") + f" LIMIT {limit}"
    conn = _connect()
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchmany(limit + 1)
            has_more = len(rows) > limit
            rows = rows[:limit]
    finally:
        conn.close()
    out = json.dumps({"rows": rows, "has_more": has_more}, ensure_ascii=False, default=str)
    return _truncate(out)


if __name__ == "__main__":
    mcp.run(transport=os.getenv("MCP_TRANSPORT", "stdio"))
