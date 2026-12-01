"""app/api/v1/mcps.py —— MCP 管理接口：上传/发布/卸载/删除（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Mcp, UserLogin
from app.schemas.admin import CatalogItemCreate, CatalogItemOut

router = APIRouter()


@router.get("", response_model=list[CatalogItemOut])
async def list_mcps(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[CatalogItemOut]:
    rows = (await db.execute(select(Mcp).order_by(Mcp.id))).scalars().all()
    return [CatalogItemOut.model_validate(m) for m in rows]


@router.post("", response_model=CatalogItemOut)
async def create_mcp(payload: CatalogItemCreate, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    mcp = Mcp(name=payload.name, version=payload.version, description=payload.description, status="draft")
    db.add(mcp)
    await db.commit()
    await db.refresh(mcp)
    return CatalogItemOut.model_validate(mcp)


@router.patch("/{mcp_id}/publish", response_model=CatalogItemOut)
async def publish_mcp(mcp_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    mcp.status = "published"
    await db.commit()
    return CatalogItemOut.model_validate(mcp)


@router.patch("/{mcp_id}/uninstall", response_model=CatalogItemOut)
async def uninstall_mcp(mcp_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    mcp.status = "uninstalled"
    await db.commit()
    return CatalogItemOut.model_validate(mcp)


@router.delete("/{mcp_id}", status_code=204)
async def delete_mcp(mcp_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> None:
    mcp = await db.get(Mcp, mcp_id)
    if mcp is None:
        raise HTTPException(404, "MCP 不存在")
    await db.delete(mcp)
    await db.commit()
