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
        "/{project_id}/branches",
        "/{project_id}/beliefs",
        "/{project_id}/clues",
        "/{project_id}/aggregates",
        "/{project_id}/storyline",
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


# ---------- M2 三视图纯逻辑 ----------

class _FactStub:
    def __init__(
        self, fact_key, content, fact_type=1, source_character_id=None,
        belief_status=0, source_span=None, updated_at=None,
    ):
        self.fact_key = fact_key
        self.content = content
        self.fact_type = fact_type
        self.source_character_id = source_character_id
        self.belief_status = belief_status
        self.source_span = source_span
        self.updated_at = updated_at


class _CharStub:
    def __init__(self, _id, name):
        self.id = _id
        self.name = name


def test_belief_topic_strips_character_suffix():
    assert novels._belief_topic("父亲之死真相@林昭") == "父亲之死真相"
    assert novels._belief_topic("父亲之死真相") == "父亲之死真相"


def test_group_beliefs_detects_contradiction():
    facts = [
        _FactStub("父亲之死真相@林昭", "相信父亲死于山贼之手", source_character_id=1),
        _FactStub("父亲之死真相@苏青梧", "相信父亲死于仇家所害", source_character_id=2),
        _FactStub("宗门秘辛", "宗门已衰落", fact_type=0),  # 世界事实被过滤
        _FactStub("师父真实身份", "相信师父是叛徒", source_character_id=1),
    ]
    chars = [_CharStub(1, "林昭"), _CharStub(2, "苏青梧")]
    topics = novels._group_beliefs(facts, chars)
    by_topic = {t["topic"]: t for t in topics}
    assert set(by_topic) == {"父亲之死真相", "师父真实身份"}
    assert by_topic["父亲之死真相"]["contradiction"] is True
    assert by_topic["师父真实身份"]["contradiction"] is False
    assert by_topic["父亲之死真相"]["items"][0]["character_name"] in {"林昭", "苏青梧"}


def test_group_beliefs_same_content_not_contradiction():
    facts = [
        _FactStub("师兄之死@林昭", "认为师兄死于暗杀", source_character_id=1),
        _FactStub("师兄之死@苏青梧", "认为师兄死于暗杀", source_character_id=2),
    ]
    topics = novels._group_beliefs(facts, [_CharStub(1, "林昭"), _CharStub(2, "苏青梧")])
    assert len(topics) == 1
    assert topics[0]["contradiction"] is False


# ---------- M4 纪律13/17：主模型按书锁定 + 审查异模型（_resolve_project_models） ----------

def test_resolve_project_models_explicit_main_model(monkeypatch):
    calls: list[dict] = []

    async def _fake_resolve(db, **kw):
        calls.append(kw)
        return {"model": kw.get("model")} if kw.get("model") else None

    monkeypatch.setattr(novels.llm_client, "resolve_chat_config", _fake_resolve)
    main, review, err = asyncio.run(novels._resolve_project_models(None, "qwen3:32b", None))
    assert (main, review, err) == ("qwen3:32b", None, None)
    assert calls[-1] == {"model": "qwen3:32b", "no_env_fallback": True, "exact_only": True}


def test_resolve_project_models_missing_main_model_errors(monkeypatch):
    async def _fake_resolve(db, **kw):
        return None

    monkeypatch.setattr(novels.llm_client, "resolve_chat_config", _fake_resolve)
    main, review, err = asyncio.run(novels._resolve_project_models(None, "ghost", None))
    assert err and "ghost" in err and "按书锁定" in err


def test_resolve_project_models_default_ollama(monkeypatch):
    calls: list[dict] = []

    async def _fake_resolve(db, **kw):
        calls.append(kw)
        if kw.get("model") is None and kw.get("prefer_provider") == "ollama":
            return {"model": "qwen3:32b"}
        return None

    monkeypatch.setattr(novels.llm_client, "resolve_chat_config", _fake_resolve)
    main, review, err = asyncio.run(novels._resolve_project_models(None, None, None))
    assert (main, review, err) == ("qwen3:32b", None, None)


def test_resolve_project_models_review_model_checked(monkeypatch):
    async def _fake_resolve(db, **kw):
        m = kw.get("model")
        if m == "ghost-review":
            return None
        return {"model": m} if m else None

    monkeypatch.setattr(novels.llm_client, "resolve_chat_config", _fake_resolve)
    main, review, err = asyncio.run(novels._resolve_project_models(None, "qwen3:32b", "deepseek-chat"))
    assert (main, review, err) == ("qwen3:32b", "deepseek-chat", None)
    _, _, err2 = asyncio.run(novels._resolve_project_models(None, "qwen3:32b", "ghost-review"))
    assert err2 and "审查模型「ghost-review」" in err2


def test_chapter_out_carries_m4_fields():
    """M4 抽取通道：ChapterOut 需携带 emotion_value/revision_count（L2 情感弧线/返修上限用）。"""
    fields = set(novels.ChapterOut.model_fields)
    assert {"emotion_value", "revision_count"} <= fields
