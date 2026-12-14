"""test_containers.py —— 容器管理：ai-router 代理降级 + 动作参数 + 配置默认值。"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest

from app.core.config import settings
from app.services import container_manager


def test_config_defaults_disabled():
    assert settings.container_mgmt_enabled is False
    assert settings.ai_router_url == ""
    assert settings.ai_router_api_key == ""


def test_request_degrade_when_no_router_url(monkeypatch):
    monkeypatch.setattr(settings, "ai_router_url", "")
    out = asyncio.run(container_manager._request("GET", "/admin/instances"))
    assert out["connected"] is False
    assert "未接入" in out["detail"]


def test_request_http_error(monkeypatch):
    import httpx

    monkeypatch.setattr(settings, "ai_router_url", "http://router:8080")
    monkeypatch.setattr(settings, "ai_router_api_key", "secret")

    class _Boom:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def request(self, *a, **kw):
            raise httpx.ConnectError("boom")

    monkeypatch.setattr(container_manager.httpx, "AsyncClient", lambda *a, **kw: _Boom())
    out = asyncio.run(container_manager._request("GET", "/admin/instances"))
    assert out["connected"] is False
    assert "ai-router 不可达" in out["detail"]


def test_request_forwards_bearer_key(monkeypatch):
    import httpx

    monkeypatch.setattr(settings, "ai_router_url", "http://router:8080")
    monkeypatch.setattr(settings, "ai_router_api_key", "secret")

    captured = {}

    class _Resp:
        status_code = 200

        def json(self):
            return {"connected": True, "instances": []}

    class _Fake:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def request(self, method, url, headers, **kw):
            captured["method"] = method
            captured["url"] = url
            captured["headers"] = headers
            return _Resp()

    monkeypatch.setattr(container_manager.httpx, "AsyncClient", lambda *a, **kw: _Fake())
    out = asyncio.run(container_manager._request("GET", "/admin/instances"))
    assert out["connected"] is True
    assert captured["url"] == "http://router:8080/admin/instances"
    assert captured["headers"]["Authorization"] == "Bearer secret"


def test_mutate_action_paths(monkeypatch):
    monkeypatch.setattr(settings, "ai_router_url", "http://router:8080")
    captured = {}

    async def _fake_req(method, path, **kw):
        captured["method"] = method
        captured["path"] = path
        captured["kw"] = kw
        return {"connected": True, "result": {}}

    monkeypatch.setattr(container_manager, "_request", _fake_req)

    asyncio.run(container_manager.mutate("42", "wake"))
    assert captured["method"] == "POST"
    assert captured["path"] == "/admin/instances/42/wake"

    asyncio.run(container_manager.mutate("42", "sleep"))
    assert captured["path"] == "/admin/instances/42/sleep"

    asyncio.run(container_manager.mutate("42", "restart"))
    assert captured["path"] == "/admin/instances/42/restart"

    asyncio.run(container_manager.mutate("42", "delete"))
    assert captured["method"] == "DELETE"
    assert captured["path"] == "/admin/instances/42"
    assert captured["kw"]["params"]["delete_pvc"] == "true"


def test_mutate_delete_keep_pvc(monkeypatch):
    monkeypatch.setattr(settings, "ai_router_url", "http://router:8080")
    captured = {}

    async def _fake_req(method, path, **kw):
        captured["kw"] = kw
        return {"connected": True, "result": {}}

    monkeypatch.setattr(container_manager, "_request", _fake_req)
    asyncio.run(container_manager.mutate("42", "delete", delete_pvc=False))
    assert captured["kw"]["params"]["delete_pvc"] == "false"


def test_mutate_unknown_action():
    with pytest.raises(KeyError):
        asyncio.run(container_manager.mutate("42", "bogus"))
