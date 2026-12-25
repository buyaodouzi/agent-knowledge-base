"""test_novels.py —— 小说台账 API 端点注册 + 6 表注册 + G1 归属校验。"""
import asyncio
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.api.v1 import novels
from app.db.base import Base


def test_novels_router_registered_paths():
    paths = [getattr(r, "path", "") for r in novels.router.routes]
    expected = {
        "/{project_id}",
        "/{project_id}/ledgers",
        "/{project_id}/characters",
        "/{project_id}/characters/{character_id}",
        "/{project_id}/facts/{fact_key}",
        "/{project_id}/foreshadows",
        "/{project_id}/foreshadows/{foreshadow_id}",
        "/{project_id}/chapters",
        "/{project_id}/chapters/{chapter_no}",
        "/{project_id}/stages/{stage}/run",
        "/{project_id}/advance",
        "/{project_id}/reject",
        "/{project_id}/memory",
    }
    missing = expected - set(paths)
    assert not missing, f"未注册端点: {missing}"


def test_novel_tables_registered_in_metadata():
    tables = set(Base.metadata.tables)
    for name in (
        "novel_project",
        "novel_character",
        "novel_fact",
        "novel_foreshadow",
        "novel_chapter",
        "novel_branch",
    ):
        assert name in tables, f"表未注册: {name}"


# ---------- G1 归属校验（纯 stub 会话，不连数据库） ----------

class _Row:
    def __init__(self, _id):
        self.id = _id


class _Result:
    def __init__(self, row):
        self._row = row

    def scalar_one_or_none(self):
        return self._row


class _FakeDb:
    """对任意 execute 返回固定行的 stub 会话（_resolve_owner 只查一次 username）。"""

    def __init__(self, row):
        self._row = row

    async def execute(self, stmt):
        return _Result(self._row)


class _FakeProject:
    def __init__(self, owner):
        self.platform_user_id = owner


def test_resolve_owner_empty_username_returns_none():
    assert asyncio.run(novels._resolve_owner(_FakeDb(_Row(1)), None)) is None
    assert asyncio.run(novels._resolve_owner(_FakeDb(_Row(1)), "")) is None


def test_resolve_owner_returns_id_when_found():
    assert asyncio.run(novels._resolve_owner(_FakeDb(_Row(7)), "alice")) == 7


def test_resolve_owner_none_when_missing():
    assert asyncio.run(novels._resolve_owner(_FakeDb(None), "ghost")) is None


def test_check_owner_without_platform_user_allows():
    asyncio.run(novels._check_owner(_FakeDb(None), _FakeProject(1), None))  # 不应抛异常


def test_check_owner_owner_match_allows(monkeypatch):
    async def fake_resolve(db, user):
        return 7

    monkeypatch.setattr(novels, "_resolve_owner", fake_resolve)
    asyncio.run(novels._check_owner(_FakeDb(None), _FakeProject(7), "alice"))  # 不应抛异常


def test_check_owner_wrong_owner_rejected(monkeypatch):
    async def fake_resolve(db, user):
        return 9

    monkeypatch.setattr(novels, "_resolve_owner", fake_resolve)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(novels._check_owner(_FakeDb(None), _FakeProject(7), "bob"))
    assert exc.value.status_code == 403


def test_check_owner_unknown_user_rejected(monkeypatch):
    async def fake_resolve(db, user):
        return None

    monkeypatch.setattr(novels, "_resolve_owner", fake_resolve)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(novels._check_owner(_FakeDb(None), _FakeProject(7), "ghost"))
    assert exc.value.status_code == 403
