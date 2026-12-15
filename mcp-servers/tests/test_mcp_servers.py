"""mcp-servers 样板单测：校验 DB 只读红线 + git 工具逻辑 + FastMCP 工具注册。

需在装有 mcp==1.30.0 + pymysql 的环境运行（如管理后台容器 ai-kb-backend）。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

MCP_DIR = Path(__file__).resolve().parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


db = _load("db_readonly", MCP_DIR / "db-readonly" / "server.py")
git = _load("git_mcp", MCP_DIR / "git" / "server.py")


# ---------- 假连接（monkeypatch db._connect） ----------

class _FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, *a, **k):
        return None

    def fetchall(self):
        return self._rows

    def fetchmany(self, n):
        return self._rows[:n]


class _FakeConn:
    def __init__(self, rows):
        self._rows = rows

    def cursor(self):
        return _FakeCursor(self._rows)

    def close(self):
        return None


# ---------- validate_select（只读红线，核心安全） ----------

@pytest.mark.parametrize("sql", [
    "SELECT * FROM t",
    "SELECT a, b FROM t WHERE x = 1",
    "select * from t limit 10",
    "  SELECT 1  ",
    "SELECT a FROM t GROUP BY a ORDER BY b",
    "SELECT a FROM t1 UNION SELECT a FROM t2",
    "SELECT 1 /* 注释里出现 DROP 也不该误判 */",
    "SELECT 1 -- 行注释 UPDATE DELETE 也只看作注释",
])
def test_validate_select_accepts(sql):
    assert db.validate_select(sql) == sql.strip()


@pytest.mark.parametrize("sql", [
    "",
    "   ",
    "INSERT INTO t VALUES (1)",
    "UPDATE t SET a = 1",
    "DELETE FROM t",
    "DROP TABLE t",
    "ALTER TABLE t ADD c INT",
    "CREATE TABLE t (id INT)",
    "TRUNCATE TABLE t",
    "GRANT SELECT ON t TO u",
    "SELECT 1; DROP TABLE t",
    "SELECT * FROM t INTO OUTFILE '/tmp/x'",
    "SELECT * FROM t INTO DUMPFILE '/tmp/x'",
    "SELECT * FROM t FOR UPDATE",
    "SELECT * FROM t LOCK IN SHARE MODE",
    "SET NAMES utf8",
    "USE other_db",
])
def test_validate_select_rejects(sql):
    with pytest.raises(ValueError):
        db.validate_select(sql)


def test_run_query_enforces_limit(monkeypatch):
    rows = [{"id": i} for i in range(150)]
    monkeypatch.setattr(db, "_connect", lambda: _FakeConn(rows))
    out = json.loads(db.run_query("SELECT * FROM t"))
    assert len(out["rows"]) == 100
    assert out["has_more"] is True


def test_run_query_respects_existing_limit(monkeypatch):
    monkeypatch.setattr(db, "_connect", lambda: _FakeConn([{"id": 1}]))
    out = json.loads(db.run_query("SELECT * FROM t LIMIT 5"))
    assert out["has_more"] is False


def test_run_query_rejects_write(monkeypatch):
    with pytest.raises(ValueError):
        db.run_query("DELETE FROM t")


def test_list_tables(monkeypatch):
    monkeypatch.setattr(db, "_connect", lambda: _FakeConn([{"Tables_in_db": "user_login"}, {"Tables_in_db": "document"}]))
    out = json.loads(db.list_tables())
    assert out["tables"] == ["user_login", "document"]


def test_describe_table_requires_name():
    with pytest.raises(ValueError):
        db.describe_table("   ")


# ---------- git 工具 ----------

def test_git_repo_requires_env():
    with pytest.raises(RuntimeError):
        git._repo()


def test_git_list_branches(monkeypatch):
    monkeypatch.setattr(git, "_git", lambda *a, **k: "branches")
    assert git.list_branches() == "branches"


def test_git_log_clamps_max_count(monkeypatch):
    seen = {}

    def fake_git(*a, **k):
        seen["args"] = a
        return "log"

    monkeypatch.setattr(git, "_git", fake_git)
    assert git.git_log(999) == "log"
    assert seen["args"] == ("log", "-50", "--oneline")


def test_git_search_requires_keyword():
    with pytest.raises(ValueError):
        git.search_code("  ")


def test_git_read_file_caps(monkeypatch):
    monkeypatch.setattr(git, "_git", lambda *a, **k: "x" * 30000)
    out = git.read_file("a.py")
    assert len(out) < 30000
    assert out.endswith("...(已截断)")


def test_git_read_file_requires_path():
    with pytest.raises(ValueError):
        git.read_file("  ")


# ---------- FastMCP 工具注册冒烟 ----------

def test_db_mcp_registers_tools():
    tools = {t.name for t in __import__("asyncio").run(db.mcp.list_tools())}
    assert tools == {"list_tables", "describe_table", "run_query"}


def test_git_mcp_registers_tools():
    tools = {t.name for t in __import__("asyncio").run(git.mcp.list_tools())}
    assert tools == {"list_branches", "list_files", "read_file", "git_log", "git_diff", "search_code"}
