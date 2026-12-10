"""app/api/v1/wiki.py —— Wiki 知识库接口：知识页列表与详情。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_visible_document_ids
from app.db.session import get_db
from app.models import UserLogin, WikiPage

router = APIRouter()


class WikiPageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    summary: str | None
    page_type: str
    department: str | None
    generated_by: str = "rule"
    source_count: int
    key_points: list | None = None
    created_at: datetime
    updated_at: datetime


class WikiPageDetail(WikiPageOut):
    content: str | None = None
    source_document_id: int | None = None


@router.get("", response_model=list[WikiPageOut])
async def list_wiki(
    search: str | None = None,
    page_type: str | None = None,
    department: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[WikiPageOut]:
    q = select(WikiPage).order_by(WikiPage.id.desc())
    # 权限过滤：非管理员只看公开/自己的文档对应的知识页
    visible_ids = await get_visible_document_ids(db, current_user)
    if visible_ids is not None:
        q = q.where(
            or_(
                WikiPage.source_document_id.is_(None),
                WikiPage.source_document_id.in_(visible_ids),
            )
        )
    if search:
        q = q.where(WikiPage.title.contains(search))
    if page_type:
        q = q.where(WikiPage.page_type == page_type)
    if department:
        q = q.where(WikiPage.department == department)
    pages = (await db.execute(q)).scalars().all()
    return list(pages)


@router.get("/{page_id}", response_model=WikiPageDetail)
async def get_wiki(
    page_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> WikiPageDetail:
    page = await db.get(WikiPage, page_id)
    if page is None:
        raise HTTPException(404, "知识页不存在")
    # 权限过滤：非管理员访问受限文档对应的知识页按 404 处理（不泄露存在性）
    visible_ids = await get_visible_document_ids(db, current_user)
    if (
        visible_ids is not None
        and page.source_document_id is not None
        and page.source_document_id not in visible_ids
    ):
        raise HTTPException(404, "知识页不存在")
    return page
