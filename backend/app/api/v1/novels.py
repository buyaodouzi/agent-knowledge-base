"""app/api/v1/novels.py —— 小说创作台账：项目 + 四本台账（人物/事实/伏笔/章节摘要）。

设计约定：
- 台账是「确定性键」读写（project_id + 事实 key / 章号 / 人物 id），不做语义检索；
- 章节/事实的写入口是「upsert」（按唯一键覆盖），供 AI-Platform 状态机与前端共同调用；
- 全部端点 require_admin：人类侧仅系统管理员可见，AI-Platform 走 service_api_key（user_type==2）放行。
"""
from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import NovelChapter, NovelCharacter, NovelFact, NovelForeshadow, NovelProject, UserLogin
from app.services import novel_writer

router = APIRouter()


def _sse(obj: dict) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


# ---------------------------------------------------------------------------
# 出入参模型
# ---------------------------------------------------------------------------
class NovelProjectCreate(BaseModel):
    name: str
    genre: str | None = None
    style_anchor: dict | None = None
    outline: dict | None = None


class NovelProjectUpdate(BaseModel):
    name: str | None = None
    genre: str | None = None
    style_anchor: dict | None = None
    outline: dict | None = None
    current_stage: str | None = None
    current_chapter: int | None = None
    status: int | None = None


class NovelProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    genre: str | None
    style_anchor: dict | None
    outline: dict | None
    current_stage: str
    current_chapter: int
    status: int
    created_at: datetime
    updated_at: datetime


class NovelProjectListOut(BaseModel):
    items: list[NovelProjectOut]
    total: int
    page: int
    page_size: int


class NovelCharacterIn(BaseModel):
    name: str
    aliases: list | None = None
    personality: str | None = None
    relationships: list | None = None
    abilities: str | None = None
    arc: str | None = None
    facts: dict | None = None


class NovelCharacterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    aliases: list | None
    personality: str | None
    relationships: list | None
    abilities: str | None
    arc: str | None
    facts: dict | None
    created_at: datetime
    updated_at: datetime


class NovelFactIn(BaseModel):
    fact_key: str
    value: str | None = None
    source_chapter: int | None = None


class NovelFactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    fact_key: str
    value: str | None
    source_chapter: int | None
    created_at: datetime
    updated_at: datetime


class NovelForeshadowIn(BaseModel):
    name: str
    form: str | None = None
    planted_chapter: int | None = None


class NovelForeshadowUpdate(BaseModel):
    name: str | None = None
    form: str | None = None
    status: int | None = None
    recycled_chapter: int | None = None


class NovelForeshadowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    form: str | None
    planted_chapter: int | None
    status: int
    recycled_chapter: int | None
    created_at: datetime
    updated_at: datetime


class NovelChapterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    chapter_no: int
    title: str | None
    content: str | None
    summary: str | None
    tokens: int
    status: int
    created_at: datetime
    updated_at: datetime


class NovelChapterUpsert(BaseModel):
    title: str | None = None
    content: str | None = None
    summary: str | None = None
    tokens: int | None = None
    status: int | None = None


class NovelLedgersOut(BaseModel):
    characters: list[NovelCharacterOut]
    facts: list[NovelFactOut]
    foreshadows: list[NovelForeshadowOut]
    chapters: list[NovelChapterOut]


# ---------------------------------------------------------------------------
# 辅助
# ---------------------------------------------------------------------------
async def _get_project(db: AsyncSession, project_id: int) -> NovelProject:
    p = await db.get(NovelProject, project_id)
    if p is None:
        raise HTTPException(404, "小说项目不存在")
    return p


# ---------------------------------------------------------------------------
# 项目 CRUD
# ---------------------------------------------------------------------------
@router.post("", response_model=NovelProjectOut)
async def create_project(
    payload: NovelProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelProject:
    p = NovelProject(
        name=payload.name,
        genre=payload.genre,
        style_anchor=payload.style_anchor,
        outline=payload.outline,
    )
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


@router.get("", response_model=NovelProjectListOut)
async def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelProjectListOut:
    total = (await db.execute(select(func.count()).select_from(NovelProject))).scalar_one()
    rows = (
        await db.execute(
            select(NovelProject).order_by(NovelProject.id.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    return NovelProjectListOut(
        items=[NovelProjectOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{project_id}", response_model=NovelProjectOut)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelProject:
    return await _get_project(db, project_id)


@router.patch("/{project_id}", response_model=NovelProjectOut)
async def update_project(
    project_id: int,
    payload: NovelProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelProject:
    p = await _get_project(db, project_id)
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(p, k, v)
    await db.commit()
    await db.refresh(p)
    return p


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> None:
    p = await _get_project(db, project_id)
    await db.delete(p)
    await db.commit()


# ---------------------------------------------------------------------------
# 四本台账汇总
# ---------------------------------------------------------------------------
@router.get("/{project_id}/ledgers", response_model=NovelLedgersOut)
async def get_ledgers(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelLedgersOut:
    await _get_project(db, project_id)
    characters = (
        await db.execute(select(NovelCharacter).where(NovelCharacter.project_id == project_id).order_by(NovelCharacter.id))
    ).scalars().all()
    facts = (
        await db.execute(select(NovelFact).where(NovelFact.project_id == project_id).order_by(NovelFact.id))
    ).scalars().all()
    foreshadows = (
        await db.execute(
            select(NovelForeshadow).where(NovelForeshadow.project_id == project_id).order_by(NovelForeshadow.id)
        )
    ).scalars().all()
    chapters = (
        await db.execute(
            select(NovelChapter).where(NovelChapter.project_id == project_id).order_by(NovelChapter.chapter_no)
        )
    ).scalars().all()
    return NovelLedgersOut(
        characters=[NovelCharacterOut.model_validate(c) for c in characters],
        facts=[NovelFactOut.model_validate(f) for f in facts],
        foreshadows=[NovelForeshadowOut.model_validate(fs) for fs in foreshadows],
        chapters=[NovelChapterOut.model_validate(ch) for ch in chapters],
    )


# ---------------------------------------------------------------------------
# 人物台账
# ---------------------------------------------------------------------------
@router.post("/{project_id}/characters", response_model=NovelCharacterOut)
async def create_character(
    project_id: int,
    payload: NovelCharacterIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelCharacter:
    await _get_project(db, project_id)
    c = NovelCharacter(project_id=project_id, **payload.model_dump())
    db.add(c)
    await db.commit()
    await db.refresh(c)
    return c


@router.patch("/{project_id}/characters/{cid}", response_model=NovelCharacterOut)
async def update_character(
    project_id: int,
    cid: int,
    payload: NovelCharacterIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelCharacter:
    c = await db.get(NovelCharacter, cid)
    if c is None or c.project_id != project_id:
        raise HTTPException(404, "人物不存在")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(c, k, v)
    await db.commit()
    await db.refresh(c)
    return c


@router.delete("/{project_id}/characters/{cid}", status_code=204)
async def delete_character(
    project_id: int,
    cid: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> None:
    c = await db.get(NovelCharacter, cid)
    if c is None or c.project_id != project_id:
        raise HTTPException(404, "人物不存在")
    await db.delete(c)
    await db.commit()


# ---------------------------------------------------------------------------
# 事实台账（upsert：按 fact_key 唯一键覆盖）
# ---------------------------------------------------------------------------
@router.post("/{project_id}/facts", response_model=NovelFactOut)
async def upsert_fact(
    project_id: int,
    payload: NovelFactIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelFact:
    await _get_project(db, project_id)
    existing = (
        await db.execute(
            select(NovelFact).where(
                NovelFact.project_id == project_id, NovelFact.fact_key == payload.fact_key
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.value = payload.value
        existing.source_chapter = payload.source_chapter
        f = existing
    else:
        f = NovelFact(project_id=project_id, **payload.model_dump())
        db.add(f)
    await db.commit()
    await db.refresh(f)
    return f


@router.delete("/{project_id}/facts/{fid}", status_code=204)
async def delete_fact(
    project_id: int,
    fid: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> None:
    f = await db.get(NovelFact, fid)
    if f is None or f.project_id != project_id:
        raise HTTPException(404, "事实不存在")
    await db.delete(f)
    await db.commit()


# ---------------------------------------------------------------------------
# 伏笔台账
# ---------------------------------------------------------------------------
@router.post("/{project_id}/foreshadows", response_model=NovelForeshadowOut)
async def create_foreshadow(
    project_id: int,
    payload: NovelForeshadowIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelForeshadow:
    await _get_project(db, project_id)
    fs = NovelForeshadow(project_id=project_id, **payload.model_dump())
    db.add(fs)
    await db.commit()
    await db.refresh(fs)
    return fs


@router.patch("/{project_id}/foreshadows/{fsid}", response_model=NovelForeshadowOut)
async def update_foreshadow(
    project_id: int,
    fsid: int,
    payload: NovelForeshadowUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelForeshadow:
    fs = await db.get(NovelForeshadow, fsid)
    if fs is None or fs.project_id != project_id:
        raise HTTPException(404, "伏笔不存在")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(fs, k, v)
    await db.commit()
    await db.refresh(fs)
    return fs


# ---------------------------------------------------------------------------
# 章节台账
# ---------------------------------------------------------------------------
@router.get("/{project_id}/chapters", response_model=list[NovelChapterOut])
async def list_chapters(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> list[NovelChapter]:
    await _get_project(db, project_id)
    return (
        await db.execute(
            select(NovelChapter).where(NovelChapter.project_id == project_id).order_by(NovelChapter.chapter_no)
        )
    ).scalars().all()


@router.get("/{project_id}/chapters/{no}", response_model=NovelChapterOut)
async def get_chapter(
    project_id: int,
    no: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelChapter:
    await _get_project(db, project_id)
    ch = (
        await db.execute(
            select(NovelChapter).where(NovelChapter.project_id == project_id, NovelChapter.chapter_no == no)
        )
    ).scalar_one_or_none()
    if ch is None:
        raise HTTPException(404, "章节不存在")
    return ch


@router.put("/{project_id}/chapters/{no}", response_model=NovelChapterOut)
async def upsert_chapter(
    project_id: int,
    no: int,
    payload: NovelChapterUpsert,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> NovelChapter:
    """按章号 upsert：AI-Platform 状态机写正文/摘要的唯一入口。"""
    await _get_project(db, project_id)
    existing = (
        await db.execute(
            select(NovelChapter).where(NovelChapter.project_id == project_id, NovelChapter.chapter_no == no)
        )
    ).scalar_one_or_none()
    data = payload.model_dump(exclude_unset=True)
    if existing is not None:
        for k, v in data.items():
            setattr(existing, k, v)
        ch = existing
    else:
        ch = NovelChapter(project_id=project_id, chapter_no=no, **data)
        db.add(ch)
    await db.commit()
    await db.refresh(ch)
    return ch


# ---------------------------------------------------------------------------
# 状态机推进（SSE）
# ---------------------------------------------------------------------------
@router.post("/{project_id}/advance")
async def advance_novel(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> StreamingResponse:
    """推进 8 环节状态机一环，SSE 流式返回进度。

    事件类型：stage / delta / stage_done / done / error（见 novel_writer.advance）。
    """

    async def gen():
        try:
            async for event in novel_writer.advance(db, project_id):
                yield _sse(event)
        except Exception as exc:  # noqa: BLE001
            yield _sse({"type": "error", "content": f"生成失败：{exc}"})

    return StreamingResponse(gen(), media_type="text/event-stream")
