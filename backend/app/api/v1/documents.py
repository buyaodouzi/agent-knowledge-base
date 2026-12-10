"""app/api/v1/documents.py —— 文档管理：异步分阶段流水线。

上传 → 文件接收 → 内容解析（清洗）→ 数据处理（人工确认元数据）→ 文本分段 → 知识入库 → 处理完成。

- 上传接口只负责落盘 + 建文档 + 建任务，随后用 asyncio.create_task 异步跑「解析」阶段；
- 解析完成后任务进入 waiting_input 状态，前端轮询 /processing 看到「数据处理」阶段，提交元数据；
- 提交元数据后再异步跑「分段 + 入库」，最终文档状态 ready。

注意：后台任务为进程内协程（单实例语义），服务重启会中断未完成任务，属可接受的轻量方案；
生产级可替换为独立 worker 队列，接口与数据结构不变。
"""
from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.core.config import settings
from app.db.session import async_session_factory, get_db
from app.models import Chunk, Document, DocumentProcessJob, KnowledgeBase, UserLogin
from app.rag.bm25 import encode_sparse
from app.rag.embedding import get_embedding
from app.rag.loader import get_loader
from app.rag.loader.image_loader import IMAGE_EXTS
from app.rag.splitter import group_children_into_parents, split_text, split_text_semantic
from app.rag.vectorstore import get_vector_store
from app.services.knowledge_build import compile_wiki_page, extract_graph
from app.schemas.document import (
    DocumentMetadataSubmit,
    DocumentOut,
    DocumentProcessingOut,
    ProcessStageOut,
)

router = APIRouter()

ALLOWED_EXTS = {"pdf", "docx", "md", "txt"} | IMAGE_EXTS

# 流水线阶段（固定顺序）与展示文案 / 里程碑进度
STAGE_ORDER = ["upload", "parse", "data", "segment", "index", "complete"]
STAGE_LABELS = {
    "upload": "文件接收",
    "parse": "内容解析（清洗）",
    "data": "数据处理",
    "segment": "文本分段",
    "index": "知识入库",
    "complete": "处理完成",
}
STAGE_PROGRESS = {
    "upload": 10,
    "parse": 35,
    "data": 45,
    "segment": 62,
    "index": 90,
    "complete": 100,
}
PERMISSION_LEVELS = {f"L{i}" for i in range(6)}


def _normalize(text: str) -> str:
    """文本清洗：去 BOM/空字节、统一换行、压缩空白。"""
    return (
        text.replace("\uFEFF", "")
        .replace("\u0000", "")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .strip()
    )


def _content_hash(text: str) -> str:
    """切片内容 SHA-256（增量重索引：内容未变则复用旧向量，跳过重新嵌入）。"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _set_stage(job: DocumentProcessJob, stage: str, status: str, progress: int) -> None:
    job.current_stage = stage
    job.status = status
    job.progress = progress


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


async def _get_job(db: AsyncSession, document_id: int) -> DocumentProcessJob | None:
    return (
        await db.execute(
            select(DocumentProcessJob).where(DocumentProcessJob.document_id == document_id)
        )
    ).scalar_one_or_none()


async def _to_out(db: AsyncSession, doc: Document) -> DocumentOut:
    uploader = await db.get(UserLogin, doc.owner_id) if doc.owner_id else None
    return DocumentOut(
        id=doc.id,
        kb_id=doc.kb_id,
        name=doc.name,
        ext=doc.ext,
        size=doc.size,
        status=doc.status,
        chunk_count=doc.chunk_count,
        summary=doc.summary,
        department=doc.department,
        permission_level=doc.permission_level,
        owner_id=doc.owner_id,
        uploader_name=uploader.username if uploader else None,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def _build_stages(job: DocumentProcessJob | None) -> list[ProcessStageOut]:
    """由任务快照推导每个阶段的可视状态。"""
    if job is None:
        return [ProcessStageOut(key=k, label=STAGE_LABELS[k], status="done") for k in STAGE_ORDER]

    current_idx = STAGE_ORDER.index(job.current_stage) if job.current_stage in STAGE_ORDER else 0
    stages: list[ProcessStageOut] = []
    for i, key in enumerate(STAGE_ORDER):
        if job.status == "failed":
            status = "failed" if key == job.current_stage else ("done" if i < current_idx else "pending")
        elif job.status == "done":
            status = "done"
        elif i < current_idx:
            status = "done"
        elif i == current_idx:
            status = "waiting_input" if job.status == "waiting_input" else "running"
        else:
            status = "pending"
        stages.append(ProcessStageOut(key=key, label=STAGE_LABELS[key], status=status))
    return stages


async def _run_parse(document_id: int) -> None:
    """异步：文件接收（已落盘）→ 内容解析（清洗）→ 暂停等待数据处理。"""
    async with async_session_factory() as db:
        doc = await db.get(Document, document_id)
        job = await _get_job(db, document_id)
        if doc is None or job is None:
            return
        try:
            _set_stage(job, "upload", "done", STAGE_PROGRESS["upload"])
            await db.commit()

            _set_stage(job, "parse", "running", 20)
            await db.commit()

            loader = get_loader(doc.ext)
            path = settings.storage_path / (doc.storage_path or f"uploads/{doc.id}.{doc.ext}")
            loaded = loader.load(str(path))
            job.extracted_text = _normalize(loaded.text)
            job.extracted_meta = loaded.segments if loaded.segments else None
            _set_stage(job, "parse", "done", STAGE_PROGRESS["parse"])

            _set_stage(job, "data", "waiting_input", STAGE_PROGRESS["data"])
            await db.commit()
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.error_msg = str(exc)[:500]
            doc.status = "failed"
            doc.error_msg = str(exc)[:500]
            await db.commit()


async def _run_index(document_id: int) -> None:
    """异步：文本分段 → 知识入库（向量化 + Qdrant）→ 处理完成。"""
    async with async_session_factory() as db:
        doc = await db.get(Document, document_id)
        job = await _get_job(db, document_id)
        if doc is None or job is None:
            return
        try:
            _set_stage(job, "segment", "running", 55)
            await db.commit()

            if settings.chunk_strategy == "semantic":
                child_chunks = await split_text_semantic(
                    job.extracted_text or "",
                    get_embedding(),
                    chunk_size=settings.chunk_size,
                    threshold=settings.semantic_threshold,
                )
            else:
                child_chunks = split_text(
                    job.extracted_text or "",
                    chunk_size=settings.chunk_size,
                    chunk_overlap=settings.chunk_overlap,
                )
            child_metas: list[dict | None] = [None] * len(child_chunks)

            # 引用溯源：有分段元数据（PDF 页 / docx 段）时逐段切分，
            # 让每个切片的 meta 记录来源页/段，检索时返回「第 N 页 / 第 N 段」。
            segments = job.extracted_meta or None
            if segments:
                seg_chunks: list[str] = []
                seg_metas: list[dict | None] = []
                for seg in segments:
                    seg_text = _normalize(str(seg.get("text") or ""))
                    if not seg_text:
                        continue
                    if settings.chunk_strategy == "semantic":
                        sub = await split_text_semantic(
                            seg_text,
                            get_embedding(),
                            chunk_size=settings.chunk_size,
                            threshold=settings.semantic_threshold,
                        )
                    else:
                        sub = split_text(
                            seg_text,
                            chunk_size=settings.chunk_size,
                            chunk_overlap=settings.chunk_overlap,
                        )
                    meta: dict = {}
                    if seg.get("page") is not None:
                        meta["page"] = int(seg["page"])
                    if seg.get("para") is not None:
                        meta["para"] = int(seg["para"])
                    for sc in sub:
                        seg_chunks.append(sc)
                        seg_metas.append(meta or None)
                if seg_chunks:
                    child_chunks = seg_chunks
                    child_metas = seg_metas

            store = get_vector_store()
            child_hashes = [_content_hash(c) for c in child_chunks]

            # 增量重索引：先取旧切片（content_hash → 旧 point id），
            # 内容未变的切片复用旧向量，跳过重新嵌入（省一次嵌入接口调用）。
            old_rows = (
                await db.execute(
                    select(Chunk.id, Chunk.content_hash).where(
                        Chunk.document_id == doc.id,
                        Chunk.chunk_type == "child",
                    )
                )
            ).all()
            old_by_hash = {r.content_hash: r.id for r in old_rows if r.content_hash}
            reuse_by_hash: dict[str, list[float]] = {}
            if old_by_hash:
                old_vectors = store.get_vectors(list(old_by_hash.values()))
                reuse_by_hash = {
                    h: old_vectors[cid]
                    for h, cid in old_by_hash.items()
                    if cid in old_vectors
                }

            # 幂等：删掉旧切片（DB 行 + 向量库 point），避免重复入库；
            # 首次重索引时旧切片 content_hash 为空，无法复用，会全量重新嵌入一次（一次性成本）。
            if old_rows:
                await db.execute(delete(Chunk).where(Chunk.document_id == doc.id))
                store.delete_by_document(doc.id)
                await db.commit()

            # 父文档检索：先落父块（parent，不索引），小块用 parent_id 指向父块。
            # 父块 = 相邻 k 个小块合并；关闭开关或空文档时无父块，小块 parent_id 为 NULL。
            k = max(1, settings.parent_chunk_children)
            parent_contents = (
                group_children_into_parents(child_chunks, k)
                if settings.parent_chunk_enabled
                else []
            )
            parent_objs = [
                Chunk(
                    document_id=doc.id,
                    kb_id=doc.kb_id,
                    seq=pi,
                    content=c,
                    chunk_type="parent",
                    content_hash=_content_hash(c),
                )
                for pi, c in enumerate(parent_contents)
            ]
            if parent_objs:
                db.add_all(parent_objs)
                await db.flush()  # 拿到父块 id，供小块回填 parent_id

            child_objs = [
                Chunk(
                    document_id=doc.id,
                    kb_id=doc.kb_id,
                    seq=i,
                    content=c,
                    chunk_type="child",
                    parent_id=(
                        parent_objs[i // k].id if parent_objs else None
                    ),
                    content_hash=child_hashes[i],
                    meta=child_metas[i],
                )
                for i, c in enumerate(child_chunks)
            ]
            db.add_all(child_objs)
            await db.flush()  # 拿到小块 id，供向量库 point id 使用
            child_ids = [c.id for c in child_objs]
            await db.commit()
            _set_stage(job, "segment", "done", STAGE_PROGRESS["segment"])
            await db.commit()

            _set_stage(job, "index", "running", 70)
            await db.commit()
            if child_chunks:
                # 仅对新增/变更切片调用嵌入接口，未变切片直接复用旧向量
                new_indices = [
                    i for i, h in enumerate(child_hashes) if h not in reuse_by_hash
                ]
                new_texts = [child_chunks[i] for i in new_indices]
                new_vectors = (
                    await get_embedding().embed_batch(
                        new_texts, batch_size=settings.embedding_batch_size
                    )
                    if new_texts
                    else []
                )
                new_vec_by_index = dict(zip(new_indices, new_vectors))
                vectors = [
                    reuse_by_hash[h]
                    if h in reuse_by_hash
                    else new_vec_by_index[i]
                    for i, h in enumerate(child_hashes)
                ]
                payloads = []
                for i, c in enumerate(child_chunks):
                    p = {"document_id": doc.id, "chunk_index": i, "content": c}
                    m = child_metas[i] or {}
                    if m.get("page") is not None:
                        p["page"] = m["page"]
                    if m.get("para") is not None:
                        p["para"] = m["para"]
                    payloads.append(p)
                sparse_vectors = [encode_sparse(c) for c in child_chunks]
                store.add(child_ids, vectors, payloads, sparse_vectors)
            doc.chunk_count = len(child_chunks)
            _set_stage(job, "index", "done", STAGE_PROGRESS["index"])

            _set_stage(job, "complete", "done", STAGE_PROGRESS["complete"])
            doc.status = "ready"
            # 编译 Wiki 知识页 + 规则抽取图谱（幂等）：只用小块文本，父块是冗余不参与
            await compile_wiki_page(db, doc, child_chunks)
            await extract_graph(db, doc, child_chunks)
            await db.commit()
        except Exception as exc:  # noqa: BLE001
            job.status = "failed"
            job.error_msg = str(exc)[:500]
            doc.status = "failed"
            doc.error_msg = str(exc)[:500]
            await db.commit()


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[DocumentOut]:
    docs = (
        await db.execute(
            select(Document).order_by(Document.id.desc())
        )
    ).scalars().all()
    return [await _to_out(db, d) for d in docs]


@router.post("", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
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
        status="pending",
        chunk_count=0,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    upload_dir = settings.storage_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / f"{doc.id}.{ext}"
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"文件超过大小限制（{settings.max_upload_mb}MB）")
    file_path.write_bytes(content)
    doc.size = len(content)
    doc.storage_path = f"uploads/{doc.id}.{ext}"

    job = DocumentProcessJob(
        document_id=doc.id, current_stage="upload", status="running", progress=0
    )
    db.add(job)
    await db.commit()

    asyncio.create_task(_run_parse(doc.id))
    return await _to_out(db, doc)


@router.get("/{document_id}/processing", response_model=DocumentProcessingOut)
async def get_processing(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> DocumentProcessingOut:
    doc = await db.get(Document, document_id)
    if doc is None or doc.deleted_at is not None:
        raise HTTPException(404, "文档不存在")
    job = await _get_job(db, document_id)
    if job is None:
        return DocumentProcessingOut(
            document_id=document_id,
            status="done",
            current_stage="complete",
            progress=100,
            doc_status=doc.status,
            stages=_build_stages(None),
        )
    return DocumentProcessingOut(
        document_id=document_id,
        status=job.status,
        current_stage=job.current_stage,
        progress=job.progress,
        error_msg=job.error_msg,
        doc_status=doc.status,
        stages=_build_stages(job),
    )


@router.post("/{document_id}/metadata", response_model=DocumentOut)
async def submit_metadata(
    document_id: int,
    payload: DocumentMetadataSubmit,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> DocumentOut:
    doc = await db.get(Document, document_id)
    if doc is None or doc.deleted_at is not None:
        raise HTTPException(404, "文档不存在")

    job = await _get_job(db, document_id)
    if job is not None and job.current_stage != "data":
        raise HTTPException(400, "当前不在数据处理阶段")

    if not payload.department.strip():
        raise HTTPException(400, "所属部门不能为空")
    if payload.permission_level not in PERMISSION_LEVELS:
        raise HTTPException(400, "权限等级无效（L0~L5）")

    doc.summary = payload.summary.strip() or None
    doc.department = payload.department.strip()
    doc.permission_level = payload.permission_level
    if job is not None:
        _set_stage(job, "data", "running", STAGE_PROGRESS["data"])
    await db.commit()

    asyncio.create_task(_run_index(document_id))
    return await _to_out(db, doc)


@router.post("/{document_id}/reindex", response_model=DocumentOut)
async def reindex_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> DocumentOut:
    """重建索引：幂等 + 增量（内容未变的切片复用旧向量，仅新增/变更切片重新嵌入）。

    用途：切换切片策略/参数后批量重建，或修复索引不一致。
    """
    doc = await db.get(Document, document_id)
    if doc is None or doc.deleted_at is not None:
        raise HTTPException(404, "文档不存在")
    job = await _get_job(db, document_id)
    if job is None or not job.extracted_text:
        raise HTTPException(400, "文档尚未解析，无法重建索引")
    doc.status = "pending"
    _set_stage(job, "segment", "running", 55)
    await db.commit()
    asyncio.create_task(_run_index(document_id))
    return await _to_out(db, doc)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> DocumentOut:
    doc = await db.get(Document, document_id)
    if doc is None or doc.deleted_at is not None:
        raise HTTPException(404, "文档不存在")
    return await _to_out(db, doc)


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> None:
    doc = await db.get(Document, document_id)
    if doc is None:
        raise HTTPException(404, "文档不存在")
    get_vector_store().delete_by_document(document_id)
    await db.delete(doc)
    await db.commit()
