"""llm_client.py 单测：chat() 温度/上下文三级解析（显式传参 → cfg 覆盖 → settings 默认）。"""
import asyncio

from app.core.config import settings
from app.services import llm_client


class _Resp:
    status_code = 200

    def json(self):
        return {"choices": [{"message": {"content": "ok"}}]}


class _Client:
    """httpx.AsyncClient 桩：记录最后一次 post 的 url 与 json body。"""

    def __init__(self, *args, **kwargs):
        self.captured = {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, headers=None, json=None):
        self.captured["url"] = url
        self.captured["body"] = json
        return _Resp()


def _cfg(**kw):
    base = {
        "model": "m",
        "base_url": "http://x/v1",
        "api_key": "",
        "provider": "deepseek",
        "temperature": None,
        "num_ctx": None,
    }
    base.update(kw)
    return base


def test_chat_defaults_read_settings(monkeypatch):
    """cfg 未按模型覆盖时，chat() 的温度与 max_tokens 应来自 settings 全局默认。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek")

    asyncio.run(llm_client.chat([{"role": "user", "content": "hi"}], cfg=cfg))

    body = client.captured["body"]
    assert body["temperature"] == settings.llm_temperature
    assert body["max_tokens"] == settings.llm_max_tokens


def test_chat_cfg_temperature_override(monkeypatch):
    """cfg 里的按模型温度应覆盖 settings 全局默认。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek", temperature=0.7)

    asyncio.run(llm_client.chat([{"role": "user", "content": "hi"}], cfg=cfg))

    assert client.captured["body"]["temperature"] == 0.7


def test_chat_cfg_num_ctx_override(monkeypatch):
    """cfg 里的按模型 num_ctx 应覆盖 settings.llm_context（Ollama）。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(
        model="qwen3:32b",
        base_url="http://host.docker.internal:11434/v1",
        provider="ollama",
        num_ctx=8192,
    )

    asyncio.run(llm_client.chat([{"role": "user", "content": "hi"}], cfg=cfg))

    assert client.captured["body"]["num_ctx"] == 8192


def test_chat_explicit_temperature_wins(monkeypatch):
    """显式传 temperature 应优先于 cfg 按模型覆盖。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek", temperature=0.7)

    asyncio.run(
        llm_client.chat([{"role": "user", "content": "hi"}], cfg=cfg, temperature=0.1)
    )

    assert client.captured["body"]["temperature"] == 0.1


def test_chat_ollama_sends_num_ctx(monkeypatch):
    """provider=ollama 且无按模型覆盖时，num_ctx 回退 settings.llm_context。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(model="qwen3:32b", base_url="http://host.docker.internal:11434/v1", provider="ollama")

    result = asyncio.run(llm_client.chat([{"role": "user", "content": "hi"}], cfg=cfg))

    assert result == "ok"
    assert client.captured["url"] == "http://host.docker.internal:11434/v1/chat/completions"
    body = client.captured["body"]
    assert body["num_ctx"] == settings.llm_context
    assert body["max_tokens"] == settings.llm_max_tokens
    assert body["temperature"] == settings.llm_temperature


def test_chat_non_ollama_omits_num_ctx(monkeypatch):
    """provider != ollama 时请求体不应带 num_ctx（云端 OpenAI 兼容接口不认识该字段）。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek")

    result = asyncio.run(llm_client.chat([{"role": "user", "content": "hi"}], cfg=cfg))

    assert result == "ok"
    assert "num_ctx" not in client.captured["body"]


def test_catalog_has_ollama_entry():
    """模型目录应包含 Ollama（本地模型，models 为空 → 前端走手动输入模型名）。"""
    from app.core.model_catalog import MODEL_CATALOG

    ollama = next((e for e in MODEL_CATALOG if e["provider"] == "Ollama"), None)
    assert ollama is not None
    assert ollama["api_base"].endswith("/v1")
    assert ollama["models"] == []
