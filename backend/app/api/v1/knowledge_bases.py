"""app/api/v1/knowledge_bases.py —— 知识库管理接口：列表、新增、更新、删除。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Document, KnowledgeBase, UserLogin

router = APIRouter()


class KnowledgeBaseCreate(BaseModel):
    name: str
    description: str | None = None


class KnowledgeBaseUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class KnowledgeBaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    doc_count: int = 0


async def _doc_counts(db: AsyncSession) -> dict[int, int]:
    rows = (
        await db.execute(select(Document.kb_id, func.count()).group_by(Document.kb_id))
    ).all()
    return {kb_id: count for kb_id, count in rows}


@router.get("", response_model=list[KnowledgeBaseOut])
async def list_kbs(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[KnowledgeBaseOut]:
    rows = (
        await db.execute(
            select(KnowledgeBase)
            .where(KnowledgeBase.deleted_at.is_(None))
            .order_by(KnowledgeBase.id)
        )
    ).scalars().all()
    counts = await _doc_counts(db)
    return [
        KnowledgeBaseOut(
            id=kb.id,
            name=kb.name,
            description=kb.description,
            doc_count=counts.get(kb.id, 0),
        )
        for kb in rows
    ]


@router.post("", response_model=KnowledgeBaseOut)
async def create_kb(
    payload: KnowledgeBaseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> KnowledgeBaseOut:
    kb = KnowledgeBase(
        name=payload.name,
        description=payload.description,
        owner_id=current_user.id,
        visibility=0,
    )
    db.add(kb)
    await db.commit()
    await db.refresh(kb)
    return KnowledgeBaseOut(id=kb.id, name=kb.name, description=kb.description, doc_count=0)


@router.patch("/{kb_id}", response_model=KnowledgeBaseOut)
async def update_kb(
    kb_id: int,
    payload: KnowledgeBaseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> KnowledgeBaseOut:
    kb = await db.get(KnowledgeBase, kb_id)
    if kb is None or kb.deleted_at is not None:
        raise HTTPException(404, "知识库不存在")
    if payload.name is not None:
        kb.name = payload.name
    if payload.description is not None:
        kb.description = payload.description
    await db.commit()
    counts = await _doc_counts(db)
    return KnowledgeBaseOut(
        id=kb.id, name=kb.name, description=kb.description, doc_count=counts.get(kb.id, 0)
    )


@router.delete("/{kb_id}", status_code=204)
async def delete_kb(
    kb_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> None:
    kb = await db.get(KnowledgeBase, kb_id)
    if kb is None or kb.deleted_at is not None:
        raise HTTPException(404, "知识库不存在")
    # 有文档时禁止删除，避免误删
    doc_count = (
        await db.execute(select(func.count()).select_from(Document).where(Document.kb_id == kb_id))
    ).scalar()
    if doc_count and doc_count > 0:
        raise HTTPException(400, "知识库内还有文档，请先删除或迁移文档")
    from datetime import datetime, timezone

    kb.deleted_at = datetime.now(timezone.utc)
    await db.commit()
