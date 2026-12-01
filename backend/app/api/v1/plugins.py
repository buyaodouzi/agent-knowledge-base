"""app/api/v1/plugins.py —— 插件管理接口：上传/发布/卸载/删除（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Plugin, UserLogin
from app.schemas.admin import CatalogItemCreate, CatalogItemOut

router = APIRouter()


@router.get("", response_model=list[CatalogItemOut])
async def list_plugins(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[CatalogItemOut]:
    rows = (await db.execute(select(Plugin).order_by(Plugin.id))).scalars().all()
    return [CatalogItemOut.model_validate(p) for p in rows]


@router.post("", response_model=CatalogItemOut)
async def create_plugin(payload: CatalogItemCreate, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    plugin = Plugin(name=payload.name, version=payload.version, description=payload.description, status="draft")
    db.add(plugin)
    await db.commit()
    await db.refresh(plugin)
    return CatalogItemOut.model_validate(plugin)


@router.patch("/{plugin_id}/publish", response_model=CatalogItemOut)
async def publish_plugin(plugin_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    plugin = await db.get(Plugin, plugin_id)
    if plugin is None:
        raise HTTPException(404, "插件不存在")
    plugin.status = "published"
    await db.commit()
    return CatalogItemOut.model_validate(plugin)


@router.patch("/{plugin_id}/uninstall", response_model=CatalogItemOut)
async def uninstall_plugin(plugin_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    plugin = await db.get(Plugin, plugin_id)
    if plugin is None:
        raise HTTPException(404, "插件不存在")
    plugin.status = "uninstalled"
    await db.commit()
    return CatalogItemOut.model_validate(plugin)


@router.delete("/{plugin_id}", status_code=204)
async def delete_plugin(plugin_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> None:
    plugin = await db.get(Plugin, plugin_id)
    if plugin is None:
        raise HTTPException(404, "插件不存在")
    await db.delete(plugin)
    await db.commit()
