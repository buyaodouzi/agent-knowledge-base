"""test_rerank_llm.py —— LLM-as-reranker 精排：fail-open + 排序逻辑。"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.rag.rerank import _fallback_order, rerank_llm


def test_fallback_order_preserves_order():
    out = _fallback_order(["a", "b", "c"], None)
    assert [r["index"] for r in out] == [0, 1, 2]
    assert all(r["score"] == 1.0 for r in out)


def test_fallback_order_truncates():
    out = _fallback_order(["a", "b", "c", "d"], 2)
    assert [r["index"] for r in out] == [0, 1]


def test_rerank_llm_empty_documents():
    out = asyncio.run(rerank_llm(None, "q", [], None))
    assert out == []


def test_rerank_llm_fallback_when_no_config(monkeypatch):
    async def _no_cfg(db):
        return None

    import app.services.llm_client as llm_client

    monkeypatch.setattr(llm_client, "resolve_chat_config", _no_cfg)
    out = asyncio.run(rerank_llm(None, "q", ["a", "b"], None))
    assert [r["index"] for r in out] == [0, 1]
    assert all(r["score"] == 1.0 for r in out)


def test_rerank_llm_success_ranking(monkeypatch):
    async def _cfg(db):
        return {"base_url": "http://x", "api_key": "k", "model": "m"}

    async def _chat_json(messages, *, cfg=None, temperature=None, max_tokens=None, **kw):
        return {"ranking": [1, 0], "scores": [0.9, 0.1]}

    import app.services.llm_client as llm_client

    monkeypatch.setattr(llm_client, "resolve_chat_config", _cfg)
    monkeypatch.setattr(llm_client, "chat_json", _chat_json)
    out = asyncio.run(rerank_llm(None, "q", ["a", "b"], None))
    assert [r["index"] for r in out] == [1, 0]
    assert abs(out[0]["score"] - 0.9) < 1e-6
    assert abs(out[1]["score"] - 0.1) < 1e-6


def test_rerank_llm_bad_ranking_fallback(monkeypatch):
    async def _cfg(db):
        return {"base_url": "http://x", "api_key": "k", "model": "m"}

    async def _chat_json(messages, *, cfg=None, temperature=None, max_tokens=None, **kw):
        return "not-a-dict"

    import app.services.llm_client as llm_client

    monkeypatch.setattr(llm_client, "resolve_chat_config", _cfg)
    monkeypatch.setattr(llm_client, "chat_json", _chat_json)
    out = asyncio.run(rerank_llm(None, "q", ["a", "b"], None))
    assert [r["index"] for r in out] == [0, 1]
