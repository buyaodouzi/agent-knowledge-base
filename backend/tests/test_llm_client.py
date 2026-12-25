"""llm_client.py 单测：chat() 温度/上下文解析（显式传参 → settings 默认；num_ctx 按模型覆盖）。"""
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
    """显式传 temperature 应优先于 settings 全局默认。"""
    client = _Client()
    monkeypatch.setattr(llm_client.httpx, "AsyncClient", lambda **kw: client)
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek")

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


# ---------- M4 模型适配层：请求体按 (环节参数 × 模型族) 归一化 ----------

def test_effort_map_tables():
    assert llm_client.REASONING_EFFORT_MAP == {"高": "max", "中": "high", "轻": "low", "关": None}
    assert llm_client.OLLAMA_THINK_MAP == {"高": True, "中": True, "轻": False, "关": False}


def test_ollama_qwen3_think_mapping():
    cfg = _cfg(model="qwen3:32b", base_url="http://host.docker.internal:11434/v1", provider="ollama", num_ctx=32768)
    body = llm_client._build_request_body(cfg, [{"role": "user", "content": "x"}], 1000, 0.7, "高", False)
    assert body["think"] is True and body["num_ctx"] == 32768
    body2 = llm_client._build_request_body(cfg, [], 1000, 0.7, "关", False)
    assert body2["think"] is False
    body3 = llm_client._build_request_body(cfg, [], 1000, 0.7, None, False)
    assert "think" not in body3


def test_ollama_non_qwen3_never_gets_think():
    cfg = _cfg(model="llama3:8b", provider="ollama")
    assert not llm_client._supports_think(cfg)
    body = llm_client._build_request_body(cfg, [], 1000, 0.7, "高", False)
    assert "think" not in body


def test_deepseek_effort_accepts_raw_and_mapped():
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek")
    b1 = llm_client._build_request_body(cfg, [], 1000, 0.7, "高", False)
    assert b1["reasoning_effort"] == "max"
    b2 = llm_client._build_request_body(cfg, [], 1000, 0.7, "max", False)  # 已映射值直透
    assert b2["reasoning_effort"] == "max"
    b3 = llm_client._build_request_body(cfg, [], 1000, 0.7, "关", False)
    assert "reasoning_effort" not in b3


def test_deepseek_reasoner_never_gets_effort():
    cfg = _cfg(model="deepseek-reasoner", api_key="k", provider="deepseek")
    body = llm_client._build_request_body(cfg, [], 1000, 0.7, "高", False)
    assert "reasoning_effort" not in body


def test_temperature_none_omitted_and_stream_flag():
    cfg = _cfg(model="deepseek-chat", api_key="k", provider="deepseek")
    body = llm_client._build_request_body(cfg, [], 1000, None, None, True)
    assert body["stream"] is True and "temperature" not in body
    body2 = llm_client._build_request_body(cfg, [], 1000, 0.3, None, False)
    assert body2["temperature"] == 0.3 and "stream" not in body2


# ---------- M4 锁定语义：exact_only（纪律17 不静默换模型） ----------

class _Row:
    def __init__(self, mid, model, provider="ollama"):
        self.id = mid
        self.model = model
        self.provider = provider
        self.api_base = "http://x/v1"
        self.api_key_encrypted = ""
        self.num_ctx = None
        self.is_default = 0


class _Scalars:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return _Scalars(self._rows)


class _FakeDb:
    def __init__(self, rows):
        self._rows = rows

    async def execute(self, stmt):
        return _Result(self._rows)


def test_resolve_chat_config_exact_only_ghost_returns_none():
    """锁定语义：model 无精确匹配时 exact_only=True 必须返回 None，不得回退默认接入点。"""
    db = _FakeDb([_Row(1, "qwen3:32b")])
    cfg = asyncio.run(
        llm_client.resolve_chat_config(db, model="ghost-model", no_env_fallback=True, exact_only=True)
    )
    assert cfg is None


def test_resolve_chat_config_without_exact_only_falls_back():
    """对照：不加 exact_only 时，无精确匹配会回退到默认接入点（普通对话语义）。"""
    db = _FakeDb([_Row(1, "qwen3:32b")])
    cfg = asyncio.run(
        llm_client.resolve_chat_config(db, model="ghost-model", no_env_fallback=True)
    )
    assert cfg is not None and cfg["model"] == "qwen3:32b"


def test_resolve_chat_config_exact_only_hit_returns_cfg():
    db = _FakeDb([_Row(1, "qwen3:32b")])
    cfg = asyncio.run(
        llm_client.resolve_chat_config(db, model="qwen3:32b", no_env_fallback=True, exact_only=True)
    )
    assert cfg is not None and cfg["model"] == "qwen3:32b" and cfg["provider"] == "ollama"
