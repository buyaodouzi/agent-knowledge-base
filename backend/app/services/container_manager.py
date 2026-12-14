"""app/services/container_manager.py —— 容器管理：代理 ai-router 管理面控制用户容器组。

设计：admin 后台**不直接持有 K8s 集群权限**，而是通过 ai-router 的 `/admin/instances`
管理面间接操作（Bearer 密钥鉴权）。未配置 ai_router_url 时降级返回 `connected=False`，
前端据此显示「未接入集群」。
"""
from __future__ import annotations

import httpx

from app.core.config import settings

_ACTION_PATHS = {
    "wake": ("POST", "/admin/instances/{uid}/wake"),
    "sleep": ("POST", "/admin/instances/{uid}/sleep"),
    "restart": ("POST", "/admin/instances/{uid}/restart"),
    "delete": ("DELETE", "/admin/instances/{uid}"),
}


async def _request(method: str, path: str, **kwargs) -> dict:
    """向 ai-router 发起管理面请求，统一返回 {connected, ...} 信封。"""
    if not settings.ai_router_url:
        return {
            "connected": False,
            "detail": "未接入 K8s 集群（未配置 ai_router_url）",
        }
    url = f"{settings.ai_router_url.rstrip('/')}{path}"
    headers = dict(kwargs.pop("headers", {}) or {})
    headers["Authorization"] = f"Bearer {settings.ai_router_api_key}"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.request(method, url, headers=headers, **kwargs)
    except httpx.HTTPError as exc:
        return {"connected": False, "detail": f"ai-router 不可达: {exc}"}
    try:
        body = r.json()
    except ValueError:
        body = {"detail": r.text or f"HTTP {r.status_code}"}
    if not isinstance(body, dict):
        body = {"detail": str(body)}
    body.setdefault("connected", r.status_code < 500 and body.get("connected") is not False)
    return body


async def list_instances() -> dict:
    return await _request("GET", "/admin/instances")


async def get_instance(user_id: str) -> dict:
    return await _request("GET", f"/admin/instances/{user_id}")


async def mutate(user_id: str, action: str, delete_pvc: bool = True) -> dict:
    """wake / sleep / restart / delete 四类操作统一入口。"""
    method, tmpl = _ACTION_PATHS[action]
    path = tmpl.format(uid=user_id)
    params = {"delete_pvc": "true" if delete_pvc else "false"} if action == "delete" else None
    return await _request(method, path, params=params)
