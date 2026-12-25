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
# 关 = 不发送该参数；Ollama 用 think 布尔（仅 qwen3 等支持思考开关的模型族）。
REASONING_EFFORT_MAP: dict[str, str | None] = {"高": "max", "中": "high", "轻": "low", "关": None}

# Ollama 思考档映射：高/中 → think=True（模型自身深度思考）；轻/关 → think=False（直出）。
OLLAMA_THINK_MAP: dict[str, bool] = {"高": True, "中": True, "轻": False, "关": False}


class ModelCallError(Exception):
    """模型调用层错误（纪律⑰ 错误分类）：网络/超时/非200 响应。

    与业务错误（校验失败、空产出）区分开：业务错误原样上抛给状态机处理；
    本异常由调用方决定是否计入熔断计数。
    """


def _supports_think(cfg: dict[str, Any]) -> bool:
    """Ollama 模型族归一：仅 qwen3 系列支持 think 开关。"""
    model = (cfg.get("model") or "").lower()
    return cfg.get("provider") == "ollama" and "qwen3" in model


def _build_request_body(
    cfg: dict[str, Any],
    messages: list[dict],
    max_tokens: int,
    temperature: float | None,
    reasoning_effort: str | None,
    stream: bool,
) -> dict[str, Any]:
    """按 (环节参数 × 模型族) 归一化构建请求体（纪律⑭ 参数按环注入、按模型族归一）。

    - temperature：所有模型族通用，None 时不发送（服务端默认）。
    - Ollama：num_ctx 透传；qwen3 族按思考档映射 think 布尔（默认不传）。
    - DeepSeek：reasoning_effort 映射为 max/high/low；deepseek-reasoner 不发送（该族不支持）。
    """
    body: dict[str, Any] = {
        "model": cfg["model"],
        "messages": messages,
        "max_tokens": max_tokens,
    }
    if stream:
        body["stream"] = True
    if temperature is not None:
        body["temperature"] = temperature
    provider = cfg.get("provider")
    model_name = (cfg.get("model") or "").lower()
    if provider == "ollama":
        eff_ctx = cfg.get("num_ctx") or settings.llm_context
        if eff_ctx and eff_ctx > 0:
            body["num_ctx"] = eff_ctx
        if reasoning_effort and reasoning_effort in OLLAMA_THINK_MAP and _supports_think(cfg):
            body["think"] = OLLAMA_THINK_MAP[reasoning_effort]
    elif provider == "deepseek":
        # 兼容两态：原始档（高/中/轻/关）经 REASONING_EFFORT_MAP 归一；已是 max/high/low 则直透。
        if reasoning_effort and "reasoner" not in model_name:
            mapped = REASONING_EFFORT_MAP.get(reasoning_effort, reasoning_effort)
            if mapped:
                body["reasoning_effort"] = mapped
    return body


async def resolve_chat_config(
    db: AsyncSession,
    *,
    model: str | None = None,
    prefer_provider: str | None = None,
    no_env_fallback: bool = False,
    exact_only: bool = False,
) -> dict[str, Any] | None:
    """解析对话模型接入配置，返回 {model, base_url, api_key, provider}；不可用返回 None。

    优先级：精确 model 匹配（纪律⑬ 按书锁定）→ prefer_provider 指定厂商（裁决 A：
    小说创作固定 Ollama）→ LlmProvider 默认接入点 → settings.llm_* 回退。
    no_env_fallback=True 时禁用环境变量回退（小说引擎锁定模型：配置缺失应显式报错，
    纪律⑰ 不静默换模型），查不到返回 None 由调用方 fail-loud。
    exact_only=True 时只接受精确 model 匹配（锁定校验：无该模型接入点即返回 None，
    不回退到 prefer_provider/默认接入点，纪律⑰）。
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
        if exact_only:
            return None  # 锁定语义：指定的模型必须存在可用接入点，否则显式失败
    if prefer_provider:
        wanted = prefer_provider.strip()
        for row in rows:
            if (row.provider or "").strip() == wanted and usable(row):
                return make(row)
    ordered = sorted(rows, key=lambda r: ((r.is_default or 0), -(r.id or 0)), reverse=True)
    for row in ordered:
        if usable(row):
            return make(row)

    # 回退：环境变量配置的对话模型（no_env_fallback=True 时跳过，纪律⑰）
    if not no_env_fallback and settings.llm_model and settings.llm_base_url:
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
    strict: bool = False,
) -> str | None:
    """调用对话模型，返回回复文本；失败返回 None（strict=True 时网络/HTTP 错误抛 ModelCallError）。

    温度与上下文解析：
    - temperature：显式传参优先，否则 settings.llm_temperature（全局默认）
    - num_ctx/think（仅 Ollama）、reasoning_effort（仅 DeepSeek）：见 _build_request_body
    """
    eff_temp = temperature
    if eff_temp is None:
        eff_temp = settings.llm_temperature

    url = f"{cfg['base_url']}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = f"Bearer {cfg['api_key']}"
    body = _build_request_body(cfg, messages, max_tokens, eff_temp, reasoning_effort, False)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, headers=headers, json=body)
    except httpx.HTTPError as exc:
        if strict:
            raise ModelCallError(f"模型调用网络错误: {exc.__class__.__name__}") from exc
        return None
    if resp.status_code != 200:
        if strict:
            snippet = (resp.text or "")[:200]
            raise ModelCallError(f"模型调用失败 HTTP {resp.status_code}: {snippet}")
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
    strict: bool = False,
):
    """流式调用对话模型，逐段 yield 增量文本；网络失败静默停止（strict=True 抛 ModelCallError）。

    兼容两种流格式：OpenAI SSE（data: {...} / data: [DONE]）与 Ollama NDJSON
    （每行一个 JSON，message.content）。
    """
    eff_temp = temperature
    if eff_temp is None:
        eff_temp = settings.llm_temperature

    url = f"{cfg['base_url']}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if cfg.get("api_key"):
        headers["Authorization"] = f"Bearer {cfg['api_key']}"
    body = _build_request_body(cfg, messages, max_tokens, eff_temp, reasoning_effort, True)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code != 200:
                    if strict:
                        snippet = ""
                        async for line in resp.aiter_lines():
                            snippet = (snippet + line)[:200]
                            if len(snippet) >= 200:
                                break
                        raise ModelCallError(f"模型流式调用失败 HTTP {resp.status_code}: {snippet}")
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
    except httpx.HTTPError as exc:
        if strict:
            raise ModelCallError(f"模型流式网络错误: {exc.__class__.__name__}") from exc
        return


async def chat_json(
    messages: list[dict],
    *,
    cfg: dict[str, Any],
    temperature: float = 0.1,
    max_tokens: int = 2048,
    timeout: float = 120.0,
    reasoning_effort: str | None = None,
    strict: bool = False,
) -> Any | None:
    """要求模型输出 JSON 对象；解析失败返回 None（调用方降级）。strict 透传给 chat。"""
    content = await chat(
        messages, cfg=cfg, temperature=temperature, max_tokens=max_tokens,
        timeout=timeout, reasoning_effort=reasoning_effort, strict=strict,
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
