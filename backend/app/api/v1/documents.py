"""app/api/v1/documents.py —— RAG 文档管理：上传（解析→切分→向量化→入库）、列表、删除（异步）。"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.config import settings
from app.db.session import get_db
from app.models import Chunk, Document, KnowledgeBase, UserLogin
from app.rag.embedding import get_embedding
from app.rag.pipeline import extract_chunks
from app.rag.vectorstore import get_vector_store
from app.schemas.document import DocumentOut

router = APIRouter()

ALLOWED_EXTS = {"pdf", "docx", "md", "txt"}


async def _get_or_create_default_kb(db: AsyncSession) -> int:
    kb = (
        await db.execute(select(KnowledgeBase).order_by(KnowledgeBase.id).limit(1))
    ).scalar_one_or_none()
    if kb is None:
        admin_id = (
            await db.execute(select(UserLogin.id).order_by(UserLogin.id).limit(1))
        ).scalar()
        kb = KnowledgeBase(name="默认知识库", owner_id=admin_id or 1, visibility=2)
        db.add(kb)
        await db.commit()
        await db.refresh(kb)
    return kb.id


async def _to_out(db: AsyncSession, doc: Document) -> DocumentOut:
    uploader = await db.get(UserLogin, doc.owner_id) if doc.owner_id else None
    return DocumentOut(
        id=doc.id,
        name=doc.name,
        ext=doc.ext,
        size=doc.size,
        status=doc.status,
        chunk_count=doc.chunk_count,
        owner_id=doc.owner_id,
        uploader_name=uploader.username if uploader else None,
        created_at=doc.created_at,
    )


@router.get("", response_model=list[DocumentOut])
async def list_documents(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[DocumentOut]:
    docs = (await db.execute(select(Document).order_by(Document.id.desc()))).scalars().all()
    return [await _to_out(db, d) for d in docs]


@router.post("", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    description: str | None = Form(None),
    kb_id: int | None = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> DocumentOut:
    filename = file.filename or "未命名"
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in ALLOWED_EXTS:
        raise HTTPException(400, f"仅支持 {', '.join(sorted(ALLOWED_EXTS))} 格式")

    if kb_id is not None:
        kb = await db.get(KnowledgeBase, kb_id)
        if kb is None or kb.deleted_at is not None:
            raise HTTPException(404, "知识库不存在")
    else:
        kb_id = await _get_or_create_default_kb(db)

    doc = Document(
        kb_id=kb_id,
        owner_id=current_user.id,
        name=filename,
        ext=ext,
        size=0,
        status="processing",
        chunk_count=0,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    upload_dir = settings.storage_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / f"{doc.id}.{ext}"
    file_path.write_bytes(await file.read())
    doc.size = file_path.stat().st_size

    try:
        chunks = extract_chunks(str(file_path), ext)
        if chunks:
            chunk_objs = [
                Chunk(document_id=doc.id, kb_id=kb_id, seq=i, content=c)
                for i, c in enumerate(chunks)
            ]
            db.add_all(chunk_objs)
            await db.commit()
            for c in chunk_objs:
                await db.refresh(c)
            vectors = await get_embedding().embed_batch(
                chunks, batch_size=settings.embedding_batch_size
            )
            payloads = [
                {"document_id": doc.id, "chunk_index": i, "content": c}
                for i, c in enumerate(chunks)
            ]
            get_vector_store().add([c.id for c in chunk_objs], vectors, payloads)
            doc.chunk_count = len(chunks)
        doc.status = "ready"
    except Exception as exc:  # noqa: BLE001
        doc.status = "failed"
        raise HTTPException(500, f"文档处理失败：{exc}") from exc
    finally:
        await db.commit()

    return await _to_out(db, doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> None:
    doc = await db.get(Document, document_id)
    if doc is None:
        raise HTTPException(404, "文档不存在")
    get_vector_store().delete_by_document(document_id)
    await db.delete(doc)
    await db.commit()
