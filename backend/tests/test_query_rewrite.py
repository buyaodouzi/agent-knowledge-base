"""query_rewrite.py 单测：查询改写 + HyDE 的 fail-open 与去重逻辑。"""
import asyncio

from app.services import llm_client, query_rewrite


def test_rewrite_no_config(monkeypatch):
    async def fake_resolve(db):
        return None

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    assert asyncio.run(query_rewrite.rewrite_query(None, "原查询")) == ["原查询"]


def test_rewrite_chat_empty(monkeypatch):
    async def fake_resolve(db):
        return {"model": "m", "base_url": "http://x", "api_key": ""}

    async def fake_chat(messages, **kwargs):
        return ""

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    monkeypatch.setattr(llm_client, "chat", fake_chat)
    assert asyncio.run(query_rewrite.rewrite_query(None, "原查询")) == ["原查询"]


def test_rewrite_success_truncate(monkeypatch):
    async def fake_resolve(db):
        return {"model": "m", "base_url": "http://x", "api_key": ""}

    async def fake_chat(messages, **kwargs):
        return "改写1\n改写2\n改写3\n改写4"

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    monkeypatch.setattr(llm_client, "chat", fake_chat)
    # 首项恒为原 query，最多再补 2 条 → 截断到 3 条
    assert asyncio.run(query_rewrite.rewrite_query(None, "原查询")) == ["原查询", "改写1", "改写2"]


def test_rewrite_dedup_original(monkeypatch):
    async def fake_resolve(db):
        return {"model": "m", "base_url": "http://x", "api_key": ""}

    async def fake_chat(messages, **kwargs):
        return "原查询\n改写1"

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    monkeypatch.setattr(llm_client, "chat", fake_chat)
    # 与原始 query 相同的改写被去重
    assert asyncio.run(query_rewrite.rewrite_query(None, "原查询")) == ["原查询", "改写1"]


def test_hyde_no_config(monkeypatch):
    async def fake_resolve(db):
        return None

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    assert asyncio.run(query_rewrite.hyde_document(None, "问题")) is None


def test_hyde_empty_content(monkeypatch):
    async def fake_resolve(db):
        return {"model": "m", "base_url": "http://x", "api_key": ""}

    async def fake_chat(messages, **kwargs):
        return None

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    monkeypatch.setattr(llm_client, "chat", fake_chat)
    assert asyncio.run(query_rewrite.hyde_document(None, "问题")) is None


def test_hyde_success(monkeypatch):
    async def fake_resolve(db):
        return {"model": "m", "base_url": "http://x", "api_key": ""}

    async def fake_chat(messages, **kwargs):
        return "假设的文档片段内容"

    monkeypatch.setattr(llm_client, "resolve_chat_config", fake_resolve)
    monkeypatch.setattr(llm_client, "chat", fake_chat)
    assert asyncio.run(query_rewrite.hyde_document(None, "问题")) == "假设的文档片段内容"
