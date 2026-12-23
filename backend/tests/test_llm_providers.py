"""llm_providers.py 单测：ollama-models 端点（httpx 桩，不依赖真实 Ollama）。"""
import asyncio

import pytest
from fastapi import HTTPException

from app.api.v1 import llm_providers


class _TagsResp:
    status_code = 200

    def __init__(self, entries):
        # entries 为原始列表，元素可以是 dict 或非 dict，用于测试过滤逻辑
        self._entries = entries

    def json(self):
        return {"models": self._entries}

    def raise_for_status(self):
        pass


class _Client:
    def __init__(self, resp=None, exc=None):
        self._resp = resp
        self._exc = exc
        self.captured_url = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url):
        self.captured_url = url
        if self._exc:
            raise self._exc
        return self._resp


def test_ollama_models_success(monkeypatch):
    """成功时应返回本地 Ollama 模型名列表，且请求根路径 /api/tags（非 /v1）。"""
    client = _Client(resp=_TagsResp([{"name": "qwen3:32b"}, {"name": "bge-m3:latest"}]))
    monkeypatch.setattr(llm_providers.httpx, "AsyncClient", lambda **kw: client)

    result = asyncio.run(llm_providers.list_ollama_models(current_user=None))

    assert result == {"models": ["qwen3:32b", "bge-m3:latest"]}
    assert client.captured_url == "http://host.docker.internal:11434/api/tags"


def test_ollama_models_filters_noise(monkeypatch):
    """应过滤掉空 name、非 dict 条目，只保留有效模型名。"""
    client = _Client(
        resp=_TagsResp(
            [
                {"name": "qwen3:32b"},
                {"name": ""},
                "not-a-dict",
                {"name": "bge-m3:latest"},
            ]
        )
    )
    monkeypatch.setattr(llm_providers.httpx, "AsyncClient", lambda **kw: client)

    result = asyncio.run(llm_providers.list_ollama_models(current_user=None))

    assert result == {"models": ["qwen3:32b", "bge-m3:latest"]}


def test_ollama_models_unreachable(monkeypatch):
    """Ollama 不可达时应抛 502。"""
    client = _Client(exc=Exception("conn refused"))
    monkeypatch.setattr(llm_providers.httpx, "AsyncClient", lambda **kw: client)

    with pytest.raises(HTTPException) as ei:
        asyncio.run(llm_providers.list_ollama_models(current_user=None))

    assert ei.value.status_code == 502
