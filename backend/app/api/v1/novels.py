"""app/api/v1/novels.py —— 「专业写小说」小说台账 API（管理后台侧）。

权限：全部 `require_admin`（管理后台系统管理员 + AI-Platform 服务账号可调）。
G1 越权防护：列表按 `platform_user_id` 过滤（服务账号调用时必带）。
SSE 端点：`POST /novels/{id}/stages/初稿/run` 流式返回（G4 两跳代理的目标端）。
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user, get_db, require_admin
from app.models import (
    NovelBranch,
    NovelChapter,
    NovelCharacter,
    NovelFact,
    NovelForeshadow,
    NovelProject,
    UserLogin,
)
from app.services import llm_client, novel_writer

router = APIRouter()


# ---------- 出入参模型 ----------

class ProjectCreate(BaseModel):
    name: str
    genre: str | None = None
    theme: str | None = None
    style_anchor: str | None = None
    main_model: str | None = None
    review_model: str | None = None
    platform_user_id: int | None = None
    platform_user: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    genre: str | None = None
    theme: str | None = None
    main_model: str | None = None
    review_model: str | None = None
    status: int | None = None


class CharacterIn(BaseModel):
    name: str
    role: str | None = None
    goal: str | None = None
    obstacle: str | None = None
    arc: str | None = None
    personality: str | None = None
    relations: dict[str, str] | None = None
    belief_note: str | None = None


class FactIn(BaseModel):
    fact_key: str
    content: str
    fact_type: int | None = 0
    source_character_id: int | None = None
    source_span: str | None = None
    belief_status: int | None = 0


class ForeshadowIn(BaseModel):
    name: str
    content: str | None = None
    planted_chapter: int = 0


class StageRunIn(BaseModel):
    instruction: str = ""


class RejectIn(BaseModel):
    reason: str


class AdvanceIn(BaseModel):
    """推进请求：force=True 表示审查返修时用户仍决定通过（人在环裁决）。"""

    force: bool = False


class BranchIn(BaseModel):
    decision_point: str
    chosen: str
    alternatives: list[str] | None = None


# ---------- 出参模型 ----------

class CharacterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    role: str | None = None
    goal: str | None = None
    obstacle: str | None = None
    arc: str | None = None
    personality: str | None = None
    relations: dict | None = None
    belief_note: str | None = None


class FactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fact_key: str
    content: str
    fact_type: int | None = None
    source_character_id: int | None = None
    source_span: str | None = None
    belief_status: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ForeshadowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    content: str | None = None
    planted_chapter: int
    status: int
    recycled_chapter: int | None = None
    recycled_note: str | None = None


class ChapterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    chapter_no: int
    title: str | None = None
    outline: dict | None = None
    content: str | None = None
    review_note: dict | None = None
    summary: str | None = None
    tokens: int | None = None
    emotion_value: int | None = None
    revision_count: int = 0
    status: int


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    genre: str | None = None
    theme: str | None = None
    style_anchor: str | None = None
    platform_user_id: int | None = None
    current_stage: str
    current_chapter: int
    main_model: str | None = None
    review_model: str | None = None
    status: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class LedgersOut(BaseModel):
    project: ProjectOut
    characters: list[CharacterOut]
    facts: list[FactOut]
    foreshadows: list[ForeshadowOut]
    chapters: list[ChapterOut]


# ---------- 辅助 ----------

def _sse(obj: Any) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


async def _get_project(db: AsyncSession, project_id: int) -> NovelProject:
    row = await db.get(NovelProject, project_id)
    if row is None:
        raise HTTPException(status_code=404, detail="小说项目不存在")
    return row


async def _resolve_owner(db: AsyncSession, platform_user: str | None) -> int | None:
    """服务账号按用户名解析平台用户 ID（admin user_login）；无此用户返回 None。"""
    if not platform_user:
        return None
    row = (
        await db.execute(select(UserLogin).where(UserLogin.username == platform_user))
    ).scalar_one_or_none()
    return row.id if row else None


async def _check_owner(db: AsyncSession, project: NovelProject, platform_user: str | None) -> None:
    """G1 越权防护：服务账号（带 platform_user）只能操作本人项目；系统管理员不限。"""
    if not platform_user:
        return
    owner = await _resolve_owner(db, platform_user)
    if owner is None or project.platform_user_id != owner:
        raise HTTPException(status_code=403, detail="无权操作该项目")


async def _build_ledgers(db: AsyncSession, project: NovelProject) -> LedgersOut:
    characters = (await db.execute(
        select(NovelCharacter).where(NovelCharacter.project_id == project.id).order_by(NovelCharacter.id)
    )).scalars().all()
    facts = (await db.execute(
        select(NovelFact).where(NovelFact.project_id == project.id).order_by(NovelFact.id)
    )).scalars().all()
    foreshadows = (await db.execute(
        select(NovelForeshadow).where(NovelForeshadow.project_id == project.id).order_by(NovelForeshadow.id)
    )).scalars().all()
    chapters = (await db.execute(
        select(NovelChapter).where(NovelChapter.project_id == project.id).order_by(NovelChapter.chapter_no)
    )).scalars().all()
    return LedgersOut(
        project=ProjectOut.model_validate(project),
        characters=[CharacterOut.model_validate(c) for c in characters],
        facts=[FactOut.model_validate(f) for f in facts],
        foreshadows=[ForeshadowOut.model_validate(f) for f in foreshadows],
        chapters=[ChapterOut.model_validate(c) for c in chapters],
    )


# ---------- 项目 ----------

@router.get("", response_model=list[ProjectOut])
async def list_projects(
    platform_user_id: int | None = Query(default=None),
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """G1：服务账号按 platform_user_id（或用户名）过滤；系统管理员不带参数可见全部。"""
    if platform_user_id is None and platform_user:
        platform_user_id = await _resolve_owner(db, platform_user)
    stmt = select(NovelProject).order_by(NovelProject.id.desc())
    if platform_user_id is not None:
        stmt = stmt.where(NovelProject.platform_user_id == platform_user_id)
    rows = (await db.execute(stmt)).scalars().all()
    return [ProjectOut.model_validate(r) for r in rows]


async def _resolve_project_models(
    db: AsyncSession, main_model: str | None, review_model: str | None
) -> tuple[str, str | None, str | None]:
    """纪律13/17 模型解析（创建/更新共用）：返回 (main_model, review_model, error)。

    - main_model 显式给 → 锁定解析（no_env_fallback），不可用即报错，不静默回退；
    - 未给 → 取默认小说模型（裁决 A：优先 Ollama），同样不可用即报错；
    - review_model 给 → 校验可解析（纪律13：审查异模型仅审查环节使用）。
    """
    main = (main_model or "").strip() or None
    if main:
        cfg = await llm_client.resolve_chat_config(db, model=main, no_env_fallback=True, exact_only=True)
        if cfg is None:
            return "", None, f"主模型「{main}」无可用接入配置（纪律13：按书锁定）"
    else:
        cfg = await llm_client.resolve_chat_config(db, prefer_provider="ollama", no_env_fallback=True)
        if cfg is None:
            return "", None, "未找到可用的小说创作模型接入（Ollama 未配置）"
        main = cfg["model"]
    review = (review_model or "").strip() or None
    if review:
        rcfg = await llm_client.resolve_chat_config(db, model=review, no_env_fallback=True, exact_only=True)
        if rcfg is None:
            return "", None, f"审查模型「{review}」无可用接入配置"
    return main, review, None


@router.post("", response_model=ProjectOut)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    admin=Depends(get_current_admin_user),
):
    owner_id = payload.platform_user_id
    if owner_id is None and payload.platform_user:
        owner_id = await _resolve_owner(db, payload.platform_user)
        if owner_id is None:
            raise HTTPException(status_code=400, detail="平台用户不存在")
    # 纪律13：主模型按书锁定——创建时解析并落库；缺配置显式报错，不静默回退
    main_model, review_model, err = await _resolve_project_models(db, payload.main_model, payload.review_model)
    if err:
        raise HTTPException(status_code=400, detail=err)
    row = NovelProject(
        name=payload.name,
        genre=payload.genre or None,
        theme=payload.theme or None,
        style_anchor=payload.style_anchor or None,
        main_model=main_model,
        review_model=review_model,
        platform_user_id=owner_id,
    )
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return ProjectOut.model_validate(row)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    return ProjectOut.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    row = await _get_project(db, project_id)
    await _check_owner(db, row, platform_user)
    updates = {
        key: getattr(payload, key)
        for key in ("name", "genre", "theme", "main_model", "review_model", "status")
        if getattr(payload, key) is not None
    }
    if "main_model" in updates or "review_model" in updates:
        main, review, err = await _resolve_project_models(
            db, updates.get("main_model", row.main_model), updates.get("review_model", row.review_model)
        )
        if err:
            raise HTTPException(status_code=400, detail=err)
        updates["main_model"] = main
        updates["review_model"] = review
    for key, value in updates.items():
        setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return ProjectOut.model_validate(row)


@router.get("/{project_id}/ledgers", response_model=LedgersOut)
async def get_ledgers(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    return await _build_ledgers(db, project)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """删除项目（FK CASCADE 连带清空全部台账）。"""
    row = await _get_project(db, project_id)
    await _check_owner(db, row, platform_user)
    await db.delete(row)
    await db.commit()


# ---------- 人物 ----------

@router.post("/{project_id}/characters", response_model=CharacterOut)
async def create_character(
    project_id: int,
    payload: CharacterIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = NovelCharacter(project_id=project_id, **payload.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return CharacterOut.model_validate(row)


@router.patch("/{project_id}/characters/{character_id}", response_model=CharacterOut)
async def update_character(
    project_id: int,
    character_id: int,
    payload: CharacterIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = await db.get(NovelCharacter, character_id)
    if row is None or row.project_id != project_id:
        raise HTTPException(status_code=404, detail="人物不存在")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return CharacterOut.model_validate(row)


@router.delete("/{project_id}/characters/{character_id}", status_code=204)
async def delete_character(
    project_id: int,
    character_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = await db.get(NovelCharacter, character_id)
    if row is None or row.project_id != project_id:
        raise HTTPException(status_code=404, detail="人物不存在")
    await db.delete(row)
    await db.commit()


# ---------- 事实（edit_ledger 落点） ----------

@router.put("/{project_id}/facts/{fact_key}", response_model=FactOut)
async def upsert_fact(
    project_id: int,
    fact_key: str,
    payload: FactIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = (
        await db.execute(
            select(NovelFact).where(NovelFact.project_id == project_id, NovelFact.fact_key == fact_key)
        )
    ).scalar_one_or_none()
    if row is None:
        row = NovelFact(project_id=project_id, fact_key=fact_key, **payload.model_dump(exclude={"fact_key"}))
        db.add(row)
    else:
        for key, value in payload.model_dump(exclude={"fact_key"}).items():
            setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return FactOut.model_validate(row)


@router.delete("/{project_id}/facts/{fact_key}", status_code=204)
async def delete_fact(
    project_id: int,
    fact_key: str,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = (
        await db.execute(
            select(NovelFact).where(NovelFact.project_id == project_id, NovelFact.fact_key == fact_key)
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="事实不存在")
    await db.delete(row)
    await db.commit()


# ---------- 伏笔 ----------

@router.post("/{project_id}/foreshadows", response_model=ForeshadowOut)
async def create_foreshadow(
    project_id: int,
    payload: ForeshadowIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = NovelForeshadow(project_id=project_id, **payload.model_dump())
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return ForeshadowOut.model_validate(row)


@router.patch("/{project_id}/foreshadows/{foreshadow_id}", response_model=ForeshadowOut)
async def update_foreshadow(
    project_id: int,
    foreshadow_id: int,
    payload: ForeshadowIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = await db.get(NovelForeshadow, foreshadow_id)
    if row is None or row.project_id != project_id:
        raise HTTPException(status_code=404, detail="伏笔不存在")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    await db.commit()
    await db.refresh(row)
    return ForeshadowOut.model_validate(row)


@router.delete("/{project_id}/foreshadows/{foreshadow_id}", status_code=204)
async def delete_foreshadow(
    project_id: int,
    foreshadow_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = await db.get(NovelForeshadow, foreshadow_id)
    if row is None or row.project_id != project_id:
        raise HTTPException(status_code=404, detail="伏笔不存在")
    await db.delete(row)
    await db.commit()


# ---------- 章节 ----------

@router.get("/{project_id}/chapters", response_model=list[ChapterOut])
async def list_chapters(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    rows = (
        await db.execute(
            select(NovelChapter).where(NovelChapter.project_id == project_id).order_by(NovelChapter.chapter_no)
        )
    ).scalars().all()
    return [ChapterOut.model_validate(c) for c in rows]


@router.get("/{project_id}/chapters/{chapter_no}", response_model=ChapterOut)
async def get_chapter(
    project_id: int,
    chapter_no: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = (
        await db.execute(
            select(NovelChapter).where(
                NovelChapter.project_id == project_id, NovelChapter.chapter_no == chapter_no
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="章节不存在")
    return ChapterOut.model_validate(row)


# ---------- 分支（假设分支视图，M2 用） ----------

class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    decision_point: str
    chosen: str | None = None
    alternatives: list | dict | None = None
    created_at: datetime | None = None


@router.get("/{project_id}/branches", response_model=list[BranchOut])
async def list_branches(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    rows = (
        await db.execute(
            select(NovelBranch).where(NovelBranch.project_id == project_id).order_by(NovelBranch.id)
        )
    ).scalars().all()
    return [BranchOut.model_validate(b) for b in rows]


@router.post("/{project_id}/branches", status_code=201)
async def create_branch(
    project_id: int,
    payload: BranchIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    row = NovelBranch(
        project_id=project_id,
        decision_point=payload.decision_point,
        chosen=payload.chosen,
        alternatives=payload.alternatives,
    )
    db.add(row)
    await db.commit()


# ---------- 状态机 ----------

@router.post("/{project_id}/stages/{stage}/run")
async def run_stage(
    project_id: int,
    stage: str,
    payload: StageRunIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """执行指定环节。初稿走 SSE 流式；其余环节同步返回 JSON。"""
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    if stage == "初稿":
        async def gen():
            try:
                async for event in novel_writer.run_draft_stream(db, project, payload.instruction):
                    yield _sse(event)
                await db.commit()
            except Exception as exc:  # noqa: BLE001 —— SSE 管道内兜底
                yield _sse({"type": "error", "content": str(exc)})
        return StreamingResponse(gen(), media_type="text/event-stream")

    result = await novel_writer.run_stage(db, project, stage, payload.instruction)
    await db.commit()
    return result


@router.post("/{project_id}/advance")
async def advance(
    project_id: int,
    payload: AdvanceIn | None = None,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """人在环确认后的正向推进（纪律⑪：每环产出等人确认后才推进）。"""
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    result = await novel_writer.advance(db, project, force=bool(payload and payload.force))
    await db.commit()
    return result


@router.post("/{project_id}/reject")
async def reject(
    project_id: int,
    payload: RejectIn,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """用户打回：按原因路由回退目标环起点。"""
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    result = await novel_writer.reject(db, project, payload.reason)
    await db.commit()
    return result


# ---------- 记忆读取（HTTP 工具面 query_memory） ----------

@router.get("/{project_id}/memory")
async def read_memory(
    project_id: int,
    keys: str | None = Query(default=None, description="逗号分隔的事实键；缺省返回全部"),
    limit: int = Query(default=40, ge=1, le=200),
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    stmt = select(NovelFact).where(NovelFact.project_id == project_id).order_by(NovelFact.id.desc())
    if keys:
        wanted = [k.strip() for k in keys.split(",") if k.strip()]
        stmt = stmt.where(NovelFact.fact_key.in_(wanted))
    facts = (await db.execute(stmt.limit(limit))).scalars().all()
    characters = (
        await db.execute(select(NovelCharacter).where(NovelCharacter.project_id == project_id).limit(30))
    ).scalars().all()
    open_foreshadows = (
        await db.execute(
            select(NovelForeshadow)
            .where(NovelForeshadow.project_id == project_id, NovelForeshadow.status == 0)
            .order_by(NovelForeshadow.planted_chapter)
        )
    ).scalars().all()
    return {
        "project": ProjectOut.model_validate(project).model_dump(),
        "facts": [FactOut.model_validate(f).model_dump() for f in facts],
        "characters": [CharacterOut.model_validate(c).model_dump() for c in characters],
        "open_foreshadows": [ForeshadowOut.model_validate(f).model_dump() for f in open_foreshadows],
    }


# ---------- M2 三视图 ----------

def _belief_topic(fact_key: str) -> str:
    """信念主题 = fact_key 去掉「@角色」后缀（「父亲之死真相@林昭」→「父亲之死真相」）。"""
    return (fact_key or "").split("@", 1)[0]


def _group_beliefs(facts: list[NovelFact], characters: list[NovelCharacter]) -> list[dict]:
    """私有信念视图：fact_type=1 按主题分组；同主题 ≥2 种不同内容 = 矛盾（纪律③允许存在）。

    返回 [{topic, contradiction, items: [{fact_key, content, character_id, character_name,
    belief_status, source_span, updated_at}]}]，主题按出现顺序排列。
    """
    name_by_id = {c.id: c.name for c in characters}
    groups: dict[str, dict] = {}
    order: list[str] = []
    for f in facts:
        if f.fact_type != 1:
            continue
        topic = _belief_topic(f.fact_key)
        if topic not in groups:
            groups[topic] = {"topic": topic, "items": []}
            order.append(topic)
        groups[topic]["items"].append(
            {
                "fact_key": f.fact_key,
                "content": f.content,
                "character_id": f.source_character_id,
                "character_name": name_by_id.get(f.source_character_id, "未知角色")
                if f.source_character_id is not None
                else "未知角色",
                "belief_status": f.belief_status,
                "source_span": f.source_span,
                "updated_at": f.updated_at.isoformat() if f.updated_at else None,
            }
        )
    result = []
    for topic in order:
        items = groups[topic]["items"]
        contents = {i["content"] for i in items}
        result.append({"topic": topic, "contradiction": len(contents) >= 2, "items": items})
    return result


@router.get("/{project_id}/beliefs")
async def list_beliefs(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """M2 私有信念视图：fact_type=1 按主题分组，矛盾组标记 contradiction=True。"""
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    facts = (
        await db.execute(select(NovelFact).where(NovelFact.project_id == project_id).order_by(NovelFact.id))
    ).scalars().all()
    characters = (
        await db.execute(select(NovelCharacter).where(NovelCharacter.project_id == project_id))
    ).scalars().all()
    topics = _group_beliefs(facts, characters)
    return {"topics": topics, "total": len(topics)}


@router.get("/{project_id}/clues")
async def list_clues(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """M2 开放线索视图：伏笔两段——未回收（开放线索）/ 已回收（含回收方式）。"""
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    rows = (
        await db.execute(
            select(NovelForeshadow)
            .where(NovelForeshadow.project_id == project_id)
            .order_by(NovelForeshadow.planted_chapter, NovelForeshadow.id)
        )
    ).scalars().all()
    open_rows = [ForeshadowOut.model_validate(f).model_dump() for f in rows if f.status == 0]
    recycled = [ForeshadowOut.model_validate(f).model_dump() for f in rows if f.status == 1]
    return {"open": open_rows, "recycled": recycled, "open_count": len(open_rows)}


# ---------- M3：聚合/闭包视图 + 情节流视图 ----------

@router.get("/{project_id}/aggregates")
async def list_aggregates(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """M3 聚合节点视图：fact_type=3（卷摘要/闭包警告/返修记录），供「层级聚合」可视下钻。"""
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    rows = (
        await db.execute(
            select(NovelFact)
            .where(NovelFact.project_id == project_id, NovelFact.fact_type == 3)
            .order_by(NovelFact.id)
        )
    ).scalars().all()
    return {"nodes": [FactOut.model_validate(f).model_dump() for f in rows], "count": len(rows)}


@router.get("/{project_id}/storyline")
async def get_storyline(
    project_id: int,
    platform_user: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """M3 情节流视图：逐章事件/情感值/伏笔埋收数据。

    数据源 = 章节表 + 伏笔表 + 世界事实的 source_span（情感弧线/伏笔追踪图/Storyline 共用）。
    """
    project = await _get_project(db, project_id)
    await _check_owner(db, project, platform_user)
    chapters = (
        await db.execute(
            select(NovelChapter)
            .where(NovelChapter.project_id == project_id)
            .order_by(NovelChapter.chapter_no)
        )
    ).scalars().all()
    foreshadows = (
        await db.execute(select(NovelForeshadow).where(NovelForeshadow.project_id == project_id))
    ).scalars().all()
    facts = (
        await db.execute(
            select(NovelFact).where(
                NovelFact.project_id == project_id, NovelFact.fact_type == 0
            )
        )
    ).scalars().all()
    facts_per_ch: dict[int, int] = {}
    for f in facts:
        span = f.source_span or ""
        if not span.startswith("第 "):
            continue
        tail = span[len("第 "):]
        num = ""
        for ch in tail:
            if ch.isdigit():
                num += ch
            else:
                break
        if num:
            facts_per_ch[int(num)] = facts_per_ch.get(int(num), 0) + 1
    items = []
    for c in chapters:
        rv = c.review_note or {}
        items.append(
            {
                "chapter_no": c.chapter_no,
                "title": c.title,
                "summary": c.summary,
                "tokens": c.tokens,
                "emotion_value": c.emotion_value,
                "status": c.status,
                "revision_count": c.revision_count,
                "verdict": rv.get("verdict"),
                "issue_count": len(rv.get("issues") or []),
                "facts_count": facts_per_ch.get(c.chapter_no, 0),
                "planted_foreshadows": [f.name for f in foreshadows if f.planted_chapter == c.chapter_no],
                "recycled_foreshadows": [
                    f.name for f in foreshadows if f.status == 1 and f.recycled_chapter == c.chapter_no
                ],
            }
        )
    return {
        "chapters": items,
        "total": len(items),
        "finished": len([i for i in items if i["status"] == 1]),
        "emotion_range": [-5, 5],
    }
