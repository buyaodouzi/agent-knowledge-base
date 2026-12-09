"""app/api/v1/tools.py —— Agent 内置工具：声明式注册表 CRUD + 按 code 执行（http/expression）。"""
from __future__ import annotations

import ast
import ipaddress
import json
import operator as _op
import re
import socket
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, require_admin
from app.core.config import settings
from app.db.session import get_db
from app.models import AgentTool, UserLogin

router = APIRouter()

# ---- expression 类型：AST 白名单求值 ----
_BIN_OPS = {
    ast.Add: _op.add,
    ast.Sub: _op.sub,
    ast.Mult: _op.mul,
    ast.Div: _op.truediv,
    ast.Pow: _op.pow,
    ast.Mod: _op.mod,
    ast.FloorDiv: _op.floordiv,
}
_UNARY_OPS = {ast.USub: _op.neg, ast.UAdd: _op.pos}


def _eval(node):
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval(node.operand))
    raise ValueError("仅支持数字与 + - * / // % ** 运算")


def _eval_expression(expr: str) -> str:
    try:
        tree = ast.parse(expr, mode="eval")
        return str(_eval(tree))
    except Exception as exc:  # noqa: BLE001
        return f"计算失败：{exc}"


def _substitute(template: str | None, args: dict) -> str:
    """把模板里的 {{参数}} 替换为实际值。"""
    if not template:
        return ""
    return re.sub(r"\{\{\s*(\w+)\s*\}\}", lambda m: str(args.get(m.group(1), "")), template)


# ---- SSRF 防护 ----
_SSRF_BLOCKED = "目标地址为内网/本机/云元数据地址，已阻止（SSRF 防护）"


def _check_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> None:
    """拒绝回环/私网/链路本地/保留/组播地址（云元数据 169.254.169.254 属链路本地）。"""
    if (
        ip.is_loopback
        or ip.is_private
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
    ):
        raise HTTPException(400, _SSRF_BLOCKED)


def _validate_url(url: str) -> None:
    """SSRF 防护：仅允许公网 http/https 地址，拒绝内网/本机/云元数据目标。

    注意：相对地址（以 / 开头）由调用方在调用本函数前拦截并转内部调用，
    不会进入此校验（内部自调用是合法且被允许的）。
    """
    try:
        parsed = urlparse(url)
    except ValueError as exc:
        raise HTTPException(400, f"URL 非法：{exc}") from exc
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(400, "仅支持 http/https 协议")
    host = parsed.hostname
    if not host:
        raise HTTPException(400, "URL 缺少主机名")

    # 云元数据：常见 hostname 形式 + 直连 IP 形式
    if host in {"169.254.169.254", "metadata.google.internal"}:
        raise HTTPException(400, _SSRF_BLOCKED)

    try:
        _check_ip(ipaddress.ip_address(host))  # host 是 IP 字面量
    except ValueError:
        # 域名：解析后逐个校验（避免 DNS 重绑定之外的直连内网域名）
        try:
            infos = socket.getaddrinfo(host, None)
        except socket.gaierror as exc:
            raise HTTPException(400, f"域名解析失败：{exc}") from exc
        for info in infos:
            _check_ip(ipaddress.ip_address(info[4][0]))


# ---- Schema ----
class ToolOut(BaseModel):
    id: int
    code: str
    name: str
    description: str | None
    params_schema: dict | None
    tool_type: str
    method: str | None
    url: str | None
    headers: dict | None
    body_template: str | None
    expression_template: str | None
    enabled: int
    require_permission: str | None


class ToolIn(BaseModel):
    code: str
    name: str
    description: str | None = None
    params_schema: dict | None = None
    tool_type: str = "http"
    method: str | None = None
    url: str | None = None
    headers: dict | None = None
    body_template: str | None = None
    expression_template: str | None = None
    enabled: int = 1
    require_permission: str | None = None


class ToolCallIn(BaseModel):
    arguments: dict = {}


class ToolCallOut(BaseModel):
    result: str


def _to_out(t: AgentTool) -> ToolOut:
    return ToolOut(
        id=t.id,
        code=t.code,
        name=t.name,
        description=t.description,
        params_schema=t.params_schema,
        tool_type=t.tool_type,
        method=t.method,
        url=t.url,
        headers=t.headers,
        body_template=t.body_template,
        expression_template=t.expression_template,
        enabled=t.enabled,
        require_permission=t.require_permission,
    )


@router.get("", response_model=list[ToolOut])
async def list_tools(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[ToolOut]:
    """工具列表（含停用；助手平台按 enabled 过滤）。"""
    rows = (await db.execute(select(AgentTool).order_by(AgentTool.id))).scalars().all()
    return [_to_out(t) for t in rows]


@router.post("", response_model=ToolOut)
async def create_tool(
    payload: ToolIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> ToolOut:
    if (
        await db.execute(select(AgentTool).where(AgentTool.code == payload.code))
    ).scalar_one_or_none():
        raise HTTPException(400, "工具编码已存在")
    t = AgentTool(**payload.model_dump())
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return _to_out(t)


@router.patch("/{tool_id}", response_model=ToolOut)
async def update_tool(
    tool_id: int,
    payload: ToolIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> ToolOut:
    t = await db.get(AgentTool, tool_id)
    if t is None:
        raise HTTPException(404, "工具不存在")
    for k, v in payload.model_dump().items():
        setattr(t, k, v)
    await db.commit()
    await db.refresh(t)
    return _to_out(t)


@router.delete("/{tool_id}")
async def delete_tool(
    tool_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> dict:
    t = await db.get(AgentTool, tool_id)
    if t is None:
        raise HTTPException(404, "工具不存在")
    await db.delete(t)
    await db.commit()
    return {"ok": True}


@router.post("/{code}/call", response_model=ToolCallOut)
async def call_tool(
    code: str,
    payload: ToolCallIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> ToolCallOut:
    """执行工具（助手平台通过 service_api_key 调用）。"""
    t = (
        await db.execute(select(AgentTool).where(AgentTool.code == code))
    ).scalar_one_or_none()
    if t is None:
        raise HTTPException(404, "工具不存在")
    if t.enabled != 1:
        raise HTTPException(403, "工具已停用")
    return ToolCallOut(result=await _execute_tool(t, payload.arguments or {}))


async def _execute_tool(t: AgentTool, args: dict) -> str:
    if t.tool_type == "expression":
        return _eval_expression(_substitute(t.expression_template, args))

    url = _substitute(t.url, args)
    headers = {k: _substitute(str(v), args) for k, v in (t.headers or {}).items()}
    if url.startswith("/"):
        url = "http://127.0.0.1:8000" + url  # 相对地址 = 管理后台自身（内部 8000）
        # 内部调用自身接口时注入服务间密钥，通过鉴权
        if settings.service_api_key:
            headers.setdefault("Authorization", f"Bearer {settings.service_api_key}")
    else:
        # 绝对地址（用户配置的外部 URL）走 SSRF 校验，阻止内网/元数据访问
        _validate_url(url)
    method = (t.method or "GET").upper()
    json_body: dict | None = None
    content: str | None = None
    if t.body_template:
        text_body = _substitute(t.body_template, args)
        try:
            json_body = json.loads(text_body)
        except json.JSONDecodeError:
            content = text_body

    async with httpx.AsyncClient(timeout=60.0) as client:
        if method == "GET":
            resp = await client.get(url, headers=headers)
        elif json_body is not None:
            resp = await client.post(url, headers=headers, json=json_body)
        elif content is not None:
            resp = await client.post(url, headers=headers, content=content)
        else:
            resp = await client.request(method, url, headers=headers)

    if resp.status_code >= 400:
        return f"工具调用失败 HTTP {resp.status_code}: {resp.text[:500]}"
    return resp.text
