"""app/api/v1/knowledge_bases.py —— 知识库管理接口：列表、新增、更新、删除。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Chunk, Document, KnowledgeBase, UserLogin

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


class DocumentBrief(BaseModel):
    id: int
    name: str
    ext: str | None
    status: str
    summary: str | None
    department: str | None
    permission_level: str
    created_at: datetime


class DepartmentCount(BaseModel):
    department: str
    count: int


class KnowledgeOverview(BaseModel):
    kb_count: int
    doc_count: int
    chunk_count: int
    ready_count: int
    processing_count: int
    failed_count: int
    departments: list[DepartmentCount]
    recent_documents: list[DocumentBrief]


@router.get("/overview", response_model=KnowledgeOverview)
async def overview(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> KnowledgeOverview:
    """知识库平台统计看板：库/文档/切片数量 + 状态分布 + 部门分布 + 最近文档。"""
    kb_count = (
        await db.execute(
            select(func.count()).select_from(KnowledgeBase).where(KnowledgeBase.deleted_at.is_(None))
        )
    ).scalar() or 0
    doc_count = (await db.execute(select(func.count()).select_from(Document))).scalar() or 0
    chunk_count = (
        await db.execute(
            select(func.count()).select_from(Chunk).where(Chunk.chunk_type == "child")
        )
    ).scalar() or 0

    status_rows = (
        await db.execute(select(Document.status, func.count()).group_by(Document.status))
    ).all()
    status_map = {s: c for s, c in status_rows}
    ready_count = status_map.get("ready", 0)
    failed_count = status_map.get("failed", 0)
    processing_count = doc_count - ready_count - failed_count

    dept_rows = (
        await db.execute(
            select(Document.department, func.count())
            .where(Document.department.isnot(None))
            .group_by(Document.department)
        )
    ).all()
    departments = [DepartmentCount(department=d, count=c) for d, c in dept_rows]

    recent = (
        await db.execute(select(Document).order_by(Document.id.desc()).limit(6))
    ).scalars().all()
    recent_documents = [
        DocumentBrief(
            id=d.id,
            name=d.name,
            ext=d.ext,
            status=d.status,
            summary=d.summary,
            department=d.department,
            permission_level=d.permission_level,
            created_at=d.created_at,
        )
        for d in recent
    ]

    return KnowledgeOverview(
        kb_count=kb_count,
        doc_count=doc_count,
        chunk_count=chunk_count,
        ready_count=ready_count,
        processing_count=processing_count,
        failed_count=failed_count,
        departments=departments,
        recent_documents=recent_documents,
    )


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
