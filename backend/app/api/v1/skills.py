"""app/api/v1/skills.py —— Skill 管理接口：上传/发布/卸载/删除（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Skill, UserLogin
from app.schemas.admin import CatalogItemCreate, CatalogItemOut

router = APIRouter()


@router.get("", response_model=list[CatalogItemOut])
async def list_skills(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[CatalogItemOut]:
    rows = (await db.execute(select(Skill).order_by(Skill.id))).scalars().all()
    return [CatalogItemOut.model_validate(s) for s in rows]


@router.post("", response_model=CatalogItemOut)
async def create_skill(payload: CatalogItemCreate, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    skill = Skill(name=payload.name, version=payload.version, description=payload.description, status="draft")
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return CatalogItemOut.model_validate(skill)


@router.patch("/{skill_id}/publish", response_model=CatalogItemOut)
async def publish_skill(skill_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    skill.status = "published"
    await db.commit()
    return CatalogItemOut.model_validate(skill)


@router.patch("/{skill_id}/uninstall", response_model=CatalogItemOut)
async def uninstall_skill(skill_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> CatalogItemOut:
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    skill.status = "uninstalled"
    await db.commit()
    return CatalogItemOut.model_validate(skill)


@router.delete("/{skill_id}", status_code=204)
async def delete_skill(skill_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> None:
    skill = await db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(404, "Skill 不存在")
    await db.delete(skill)
    await db.commit()
