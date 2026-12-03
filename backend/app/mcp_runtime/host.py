"""MCP 运行时宿主：连接已发布的 MCP 服务器，维护会话，提供 tools 列表与调用。

只依赖 MCP SDK + 标准库，通过「配置 dict」与外部交互，便于未来拆成独立容器（方案 B）。

配置 dict（由调用方构造）：
    {
        "id": int,            # MCP id（会话缓存 key）
        "mcp_type": "stdio" | "http",
        "command": str,       # stdio 启动命令
        "args": list,         # stdio 参数
        "env": dict,          # stdio 环境变量
        "url": str,           # http 端点
        "package_dir": str | None,  # 上传包的绝对目录（作为 cwd）
    }
"""
from __future__ import annotations

import asyncio
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# 会话缓存：mcp_id -> (session, transport_context)
_sessions: dict[int, ClientSession] = {}
_contexts: dict[int, Any] = {}
_lock = asyncio.Lock()


async def _open(cfg: dict) -> tuple[ClientSession, Any]:
    """按配置打开一条 MCP 连接，返回 (session, context)。"""
    if cfg.get("mcp_type") == "http":
        from mcp.client.streamable_http import streamablehttp_client

        ctx = streamablehttp_client(cfg.get("url"))
    else:
        params = StdioServerParameters(
            command=cfg.get("command") or "python",
            args=cfg.get("args") or [],
            env={str(k): str(v) for k, v in (cfg.get("env") or {}).items()},
            cwd=cfg.get("package_dir"),
        )
        ctx = stdio_client(params)
    read, write = await ctx.__aenter__()
    session = ClientSession(read, write)
    await session.__aenter__()
    await session.initialize()
    return session, ctx


async def _get_session(cfg: dict) -> ClientSession:
    """懒加载：首次访问时拉起进程并初始化会话，之后复用。"""
    sid = cfg["id"]
    if sid in _sessions:
        return _sessions[sid]
    async with _lock:
        if sid in _sessions:
            return _sessions[sid]
        session, ctx = await _open(cfg)
        _sessions[sid] = session
        _contexts[sid] = ctx
        return session


async def list_tools(cfg: dict) -> list[dict]:
    """返回该 MCP 的 tools 列表：[{name, description, input_schema}]。"""
    try:
        session = await _get_session(cfg)
        result = await session.list_tools()
    except Exception:
        await close_session(cfg["id"])
        return []
    return [
        {
            "name": t.name,
            "description": (t.description or "").strip(),
            "input_schema": t.inputSchema or {},
        }
        for t in result.tools
    ]


async def call_tool(cfg: dict, name: str, arguments: dict) -> str:
    """调用该 MCP 的某个工具，返回文本结果。失败时返回带前缀的错误字符串。"""
    try:
        session = await _get_session(cfg)
        result = await session.call_tool(name, arguments)
    except Exception as exc:  # noqa: BLE001
        await close_session(cfg["id"])
        return f"MCP 调用异常：{exc}"

    parts: list[str] = []
    for c in result.content:
        if hasattr(c, "text"):
            parts.append(c.text)
        else:
            parts.append(str(c))
    text = "".join(parts)
    if getattr(result, "isError", False):
        return f"MCP 调用出错：{text}"
    return text


async def close_session(mcp_id: int) -> None:
    """关闭并清理指定 MCP 的会话（删除/卸载/失败重连时调用）。"""
    async with _lock:
        session = _sessions.pop(mcp_id, None)
        ctx = _contexts.pop(mcp_id, None)
    if session is not None:
        try:
            await session.__aexit__(None, None, None)
        except Exception:
            pass
    if ctx is not None:
        try:
            await ctx.__aexit__(None, None, None)
        except Exception:
            pass
