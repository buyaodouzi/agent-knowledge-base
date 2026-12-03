"""app/api/v1/mcps.py —— MCP 管理接口（异步）。

支持两种录入方式：
- 新增（自研）：JSON 配置，mcp_type=stdio 需 command / http 需 url
- 上传（第三方）：multipart zip，包内 mcp.json 清单（command/args/env）或默认 python server.py

发布后助手平台可连接并加载其 tools；上传包通过 GET /mcps/{id}/download 拉取。
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.config import settings
from app.db.session import get_db
from app.mcp_runtime import call_tool as runtime_call_tool, close_session, list_tools as runtime_list_tools
from app.models import Mcp, UserLogin
from app.schemas.admin import McpCallRequest, McpConfigCreate, McpOut

router = APIRouter()

ALLOWED_EXT = {"zip"}


def _safe_extract(data: bytes, dest: Path) -> None:
    """安全解压 zip：拒绝绝对路径与 ..（zip-slip 防护）。"""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        dest_root = dest.resolve()
        for info in zf.infolist():
            name = info.filename
            if name.startswith("/") or ".." in name.split("/"):
                raise HTTPException(400, f"zip 含非法路径：{name}")
            target = (dest / name).resolve()
            if not str(target).startswith(str(dest_root)):
                raise HTTPException(400, f"zip 路径越界：{name}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(zf.read(info))


def _zip_dir(pkg_dir: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(pkg_dir.rglob("*")):
            if f.is_file():
                zf.write(f, f.relative_to(pkg_dir))
    return buf.getvalue()


def _to_cfg(mcp: Mcp) -> dict:
    """把 ORM 对象转成 mcp_runtime 需要的配置 dict（与 DB/Web 解耦，便于拆 B）。"""
    return {
        "id": mcp.id,
        "mcp_type": mcp.mcp_type,
        "command": mcp.command,
        "args": mcp.args,
        "env": mcp.env,
        "url": mcp.url,
        "package_dir": str(settings.storage_path / mcp.storage_path) if mcp.storage_path else None,
    }


@router.get("", response_model=list[McpOut])
async def list_mcps(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[McpOut]:
    rows = (await db.execute(select(Mcp).order_by(Mcp.id))).scalars().all()
    return [McpOut.model_validate(m) for m in rows]


@router.post("", response_model=McpOut)
async def create_mcp(
    payload: McpConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> McpOut:
    name = payload.name.strip()
    if not name:
        raise HTTPException(400, "MCP 名称不能为空")

    mcp_type = payload.mcp_type or "stdio"
    if mcp_type == "stdio" and not (payload.command or "").strip():
        raise HTTPException(400, "stdio 类型需填写启动命令")
    if mcp_type == "http" and not (payload.url or "").strip():
        raise HTTPException(400, "http 类型需填写端点 URL")
    if mcp_type not in {"stdio", "http"}:
        raise HTTPException(400, "mcp_type 仅支持 stdio / http")

    mcp = Mcp(
        name=name,
        version=payload.version or "1.0.0",
        description=payload.description,
        mcp_type=mcp_type,
        command=payload.command.strip() if payload.command else None,
        args=payload.args,
        env=payload.env,
        url=payload.url.strip() if payload.url else None,
        status="draft",
        uploader_id=current_user.id,
    )
    db.add(mcp)
    await db.commit()
    await db.refresh(mcp)
    return McpOut.model_validate(mcp)


@router.post("/upload", response_model=McpOut)
async def upload_mcp(
    file: UploadFile = File(...),
    name: str = Form(...),
    version: str = Form("1.0.0"),
    description: str | None = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> McpOut:
    name = name.strip()
    if not name:
        raise HTTPException(400, "MCP 名称不能为空")
    if Path(file.filename or "").suffix.lower().lstrip(".") not in ALLOWED_EXT:
        raise HTTPException(400, "仅支持 .zip 文件")

    content = await file.read()

    mcp = Mcp(
        name=name,
        version=version or "1.0.0",
        description=description,
        mcp_type="stdio",
        status="draft",
        uploader_id=current_user.id,
    )
    db.add(mcp)
    await db.commit()
    await db.refresh(mcp)

    # 解压到 storage
    pkg_dir = settings.storage_path / "mcps" / str(mcp.id)
    pkg_dir.mkdir(parents=True, exist_ok=True)
    _safe_extract(content, pkg_dir)

    # 读 mcp.json 清单；没有则默认 python server.py
    manifest = {}
    mf = pkg_dir / "mcp.json"
    if mf.exists():
        try:
            manifest = json.loads(mf.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise HTTPException(400, f"mcp.json 不是合法 JSON：{exc}") from exc

    mcp.command = manifest.get("command", "python")
    mcp.args = manifest.get("args", ["server.py"])
    mcp.env = manifest.get("env")
    mcp.storage_path = f"mcps/{mcp.id}"
    await db.commit()

    return McpOut.model_validate(mcp)


@router.get("/{mcp_id}/download")
async def download_mcp(
    mcp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> StreamingResponse:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    if not mcp.storage_path:
        raise HTTPException(400, "该 MCP 为配置型，无上传包")
    pkg_dir = settings.storage_path / mcp.storage_path
    if not pkg_dir.is_dir():
        raise HTTPException(400, "MCP 包缺失")

    data = _zip_dir(pkg_dir)
    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="mcp_{mcp_id}.zip"'},
    )


@router.get("/{mcp_id}/tools")
async def mcp_tools(
    mcp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[dict]:
    """列出该 MCP 的 tools（供助手平台构建 Agent 工具）。"""
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    if mcp.status != "published":
        raise HTTPException(400, "仅已发布的 MCP 可调用")
    return await runtime_list_tools(_to_cfg(mcp))


@router.post("/{mcp_id}/call")
async def mcp_call(
    mcp_id: int,
    payload: McpCallRequest,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    """调用该 MCP 的某个工具，返回文本结果。"""
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    if mcp.status != "published":
        raise HTTPException(400, "仅已发布的 MCP 可调用")
    result = await runtime_call_tool(_to_cfg(mcp), payload.name, payload.arguments)
    return {"result": result}


@router.patch("/{mcp_id}/publish", response_model=McpOut)
async def publish_mcp(
    mcp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> McpOut:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    mcp.status = "published"
    await db.commit()
    return McpOut.model_validate(mcp)


@router.patch("/{mcp_id}/uninstall", response_model=McpOut)
async def uninstall_mcp(
    mcp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> McpOut:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    mcp.status = "uninstalled"
    await close_session(mcp_id)
    await db.commit()
    return McpOut.model_validate(mcp)


@router.delete("/{mcp_id}", status_code=204)
async def delete_mcp(
    mcp_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> None:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    if mcp.storage_path:
        import shutil

        shutil.rmtree(settings.storage_path / mcp.storage_path, ignore_errors=True)
    await close_session(mcp_id)
    await db.delete(mcp)
    await db.commit()
