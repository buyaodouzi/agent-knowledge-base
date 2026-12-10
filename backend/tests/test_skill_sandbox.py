"""test_skill_sandbox.py —— ⑦ 工具执行沙箱：输出上限读取。"""
from __future__ import annotations

import asyncio

from app.api.v1.skills import _read_capped


def _run(coro):
    return asyncio.run(coro)


def test_read_capped_truncates():
    async def go():
        reader = asyncio.StreamReader()
        reader.feed_data(b"x" * 100000)  # 100KB 输入 > 64KB 上限
        reader.feed_eof()
        return await _read_capped(reader, 64 * 1024)

    assert len(_run(go())) == 64 * 1024


def test_read_capped_under_limit():
    async def go():
        reader = asyncio.StreamReader()
        reader.feed_data(b"hello")
        reader.feed_eof()
        return await _read_capped(reader, 1024)

    assert _run(go()) == b"hello"


def test_read_capped_empty():
    async def go():
        reader = asyncio.StreamReader()
        reader.feed_eof()
        return await _read_capped(reader, 1024)

    assert _run(go()) == b""


def test_read_capped_none_stream():
    async def go():
        return await _read_capped(None, 1024)

    assert _run(go()) == b""
