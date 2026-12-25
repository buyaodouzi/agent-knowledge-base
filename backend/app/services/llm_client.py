"""app/services/llm_client.py —— 对话模型客户端（OpenAI 兼容协议，异步）。

admin 后端此前只有嵌入/重排用 httpx，缺少一个统一的对话模型调用入口。
这里补一个轻量客户端，供「LLM 自动编译 Wiki」等知识加工场景复用：

- resolve_chat_config(db)：优先取 LlmProvider 表里 purpose=1(对话)、enabled=1、
  is_default=1 的接入点（api_key 落库密文，这里解密）；表里没有则回退到
  settings.llm_* 环境变量。
- chat(messages, ...)：调用 {base_url}/chat/completions，返回回复文本。
- chat_json(messages, ...)：要求模型输出 JSON，解析失败返回 None（调用方降级）。

设计原则：知识加工是「锦上添花」环节，任何异常都应 fail-open（返回 None），
由调用方回退到规则拼接，绝不能因为 LLM 不可用而把整条文档索引流程搞失败。
"""
from __future__ import annotations

import json
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decrypt_secret
from app.models import LlmProvider

# 思考档 → DeepSeek reasoning_effort 映射（与 AI-Platform REASONING_EFFORT_MAP 对齐）。
# 关 = 不发送该参数；Ollama 无思考档概念，静默忽略。
REASONING_EFFORT_MAP: dict[str, str | None] = {"高": "max", "中": "high", "轻": "low", "关": None}


async def resolve_chat_config(
    db: AsyncSession,
    *,
    model: str | None = None,
    prefer_provider: str | None = None,
) -> dict[str, Any] | None:
    """解析对话模型接入配置，返回 {model, base_url, api_key, provider}；不可用返回 None。

    优先级：精确 model 匹配（纪律⑬ 按书锁定）→ prefer_provider 指定厂商（裁决 A：
    小说创作固定 Ollama）→ LlmProvider 默认接入点 → settings.llm_* 回退。
    """
    rows = (
        await db.execute(
            select(LlmProvider).where(LlmProvider.purpose == 1, LlmProvider.enabled == 1)
        )
    ).scalars().all()

    def usable(row: LlmProvider) -> bool:
        return bool((row.model or "").strip()) and bool((row.api_base or "").strip())

    def make(row: LlmProvider) -> dict[str, Any]:
        return {
            "model": (row.model or "").strip(),
            "base_url": (row.api_base or "").strip().rstrip("/"),
            "api_key": decrypt_secret(row.api_key_encrypted) or "",
            "provider": row.provider,
            "num_ctx": row.num_ctx,  # 按模型覆盖上下文；None=用全局默认
        }

    if model:
        wanted = model.strip()
        for row in rows:
            if (row.model or "").strip() == wanted and usable(row):
                return make(row)
    if prefer_provider:
        wanted = prefer_provider.strip()
        for row in rows:
            if (row.provider or "").strip() == wanted and usable(row):
                return make(row)
    ordered = sorted(rows, key=lambda r: ((r.is_default or 0), -(r.id or 0)), reverse=True)
    for row in ordered:
        if usable(row):
            return make(row)

    # 回退：环境变量配置的对话模型
    if settings.llm_model and settings.llm_base_url:
        return {
            "model": settings.llm_model,
            "base_url": settings.llm_base_url.rstrip("/"),
            "api_key": settings.llm_api_key,
            "provider": settings.llm_provider,
            "num_ctx": None,
        }
    return None


async def chat(
    messages: list[dict],
    *,
    cfg: dict[str, Any],
    temperature: float | None = None,
    max_tokens: int = settings.llm_max_tokens,
    timeout: float = 120.0,
    reasoning_effort: str | None = None,
) -> str | None:
    """调用对话模型，返回回复文本；失败返回 None。

    温度与上下文解析：
    - temperature：显式传参优先，否则 settings.llm_temperature（全局默认）
    - num_ctx（仅 Ollama）：cfg["num_ctx"] 优先，否则 settings.llm_context
    - reasoning_effort（仅 DeepSeek）：传 REASONING_EFFORT_MAP 映射后的值
      （"max"/"high"/"low"），None=不发送
    """
    eff_temp = temperature
    if eff_temp is None:
        eff_temp = settings.llm_temperature
    eff_ctx = cfg.get("num_ctx") or settings.llm_context

    url = f"{cfg['base_url']}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = f"Bearer {cfg['api_key']}"
    body: dict[str, Any] = {
        "model": cfg["model"],
        "messages": messages,
        "max_tokens": max_tokens,
    }
    if eff_temp is not None:
        body["temperature"] = eff_temp
    if cfg.get("provider") == "ollama" and eff_ctx > 0:
        body["num_ctx"] = eff_ctx
    if reasoning_effort and cfg.get("provider") == "deepseek":
        body["reasoning_effort"] = reasoning_effort
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, headers=headers, json=body)
    except httpx.HTTPError:
        return None
    if resp.status_code != 200:
        return None
    try:
        data = resp.json()
        return (data["choices"][0]["message"]["content"] or "").strip()
    except (ValueError, KeyError, IndexError, TypeError):
        return None


async def chat_stream(
    messages: list[dict],
    *,
    cfg: dict[str, Any],
    temperature: float | None = None,
    max_tokens: int = settings.llm_max_tokens,
    timeout: float = 300.0,
    reasoning_effort: str | None = None,
):
    """流式调用对话模型，逐段 yield 增量文本；网络失败静默停止（已 yield 部分仍有效）。

    兼容两种流格式：OpenAI SSE（data: {...} / data: [DONE]）与 Ollama NDJSON
    （每行一个 JSON，message.content）。
    """
    eff_temp = temperature
    if eff_temp is None:
        eff_temp = settings.llm_temperature
    eff_ctx = cfg.get("num_ctx") or settings.llm_context

    url = f"{cfg['base_url']}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = f"Bearer {cfg['api_key']}"
    body: dict[str, Any] = {
        "model": cfg["model"],
        "messages": messages,
        "max_tokens": max_tokens,
        "stream": True,
    }
    if eff_temp is not None:
        body["temperature"] = eff_temp
    if cfg.get("provider") == "ollama" and eff_ctx > 0:
        body["num_ctx"] = eff_ctx
    if reasoning_effort and cfg.get("provider") == "deepseek":
        body["reasoning_effort"] = reasoning_effort
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code != 200:
                    return
                async for line in resp.aiter_lines():
                    if not line or not line.strip():
                        continue
                    payload_line = line.strip()
                    if payload_line.startswith("data:"):
                        payload_line = payload_line[5:].strip()
                    if payload_line == "[DONE]":
                        return
                    try:
                        obj = json.loads(payload_line)
                    except ValueError:
                        continue
                    delta = ((obj.get("choices") or [{}])[0].get("delta")) or {}
                    piece = delta.get("content") or (obj.get("message") or {}).get("content")
                    if piece:
                        yield piece
    except httpx.HTTPError:
        return


async def chat_json(
    messages: list[dict],
    *,
    cfg: dict[str, Any],
    temperature: float = 0.1,
    max_tokens: int = 2048,
    timeout: float = 120.0,
    reasoning_effort: str | None = None,
) -> Any | None:
    """要求模型输出 JSON 对象；解析失败返回 None（调用方降级）。

    解析策略：优先解析整段内容；若模型输出被 ```json 围栏包裹则剥掉再解析。
    """
    content = await chat(
        messages, cfg=cfg, temperature=temperature, max_tokens=max_tokens,
        timeout=timeout, reasoning_effort=reasoning_effort,
    )
    if not content:
        return None
    candidate = content.strip()
    if candidate.startswith("```"):
        # 去掉 ```json ... ``` 围栏
        candidate = candidate.strip("`")
        if candidate.lower().startswith("json"):
            candidate = candidate[4:]
        candidate = candidate.strip()
    try:
        return json.loads(candidate)
    except (ValueError, TypeError):
        # 兜底：提取首个 { 到最后一个 } 之间的内容再试一次
        start = content.find("{")
        end = content.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(content[start : end + 1])
            except (ValueError, TypeError):
                return None
        return None
