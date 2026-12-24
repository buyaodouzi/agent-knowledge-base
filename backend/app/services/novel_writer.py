"""app/services/novel_writer.py —— 小说创作 8 环节状态机。

每环一次 LLM 调用，产出直接写入五张台账表（novel_project/character/fact/foreshadow/chapter）。
逐环推进（指针 current_stage / current_chapter 持久化在 novel_project）：

  开局一次性：构思 → 深化构思 → 人物种子 → 全书规划
  每章循环：  章节框架 → 初稿 → 审查 → 定稿（定稿后 current_chapter += 1，回到章节框架）

设计原则：
- 台账是「确定性键」读写，非语义召回——长篇最怕「父亲已死」召回成「父亲的旧部」；
- 每环产出强制注入下一环（上一环的框架/审查意见作为下一环输入）；
- 初稿走流式 chat_stream（SSE 逐段回传），其余环走非流式 chat/chat_json；
- 创意写作温度 NOVEL_TEMPERATURE 高于知识加工，保证文采。
"""
from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from typing import Any, Awaitable, Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import NovelChapter, NovelCharacter, NovelFact, NovelForeshadow, NovelProject
from app.services import llm_client

# 8 环节顺序（与 novel_project.current_stage 对齐）
STAGE_ORDER = ["构思", "深化构思", "人物种子", "全书规划", "章节框架", "初稿", "审查", "定稿"]

# 各环「专业化角色」：多 Agent 编排以角色化 system 提示落地（每环一个专属心智）
_STAGE_ROLES = {
    "构思": "创意策划人",
    "深化构思": "文风设计师",
    "人物种子": "角色塑造师",
    "全书规划": "故事架构师",
    "章节框架": "情节设计师",
    "初稿": "文采斐然的小说家",
    "审查": "严格的资深编辑",
    "定稿": "精益求精的定稿作家",
}

# 创意写作温度（高于知识加工，保证文采；与 Agent 级温度语义一致）
NOVEL_TEMPERATURE = 1.1
# 章节正文单次最大 token（长篇正文，需大于默认 2048）
CHAPTER_MAX_TOKENS = 4096


def _next_pointers(stage: str, chapter: int) -> tuple[str, int]:
    """推进一环后的 (next_stage, next_chapter)。"""
    idx = STAGE_ORDER.index(stage)
    nxt = STAGE_ORDER[idx + 1] if idx + 1 < len(STAGE_ORDER) else "章节框架"
    nchapter = chapter
    if stage == "全书规划":
        nchapter = 1  # 规划完成，开始写第一章
    elif stage == "定稿":
        nchapter = chapter + 1  # 本章定稿，写下一章
    return nxt, nchapter


def _build_chapter_summaries(chapters: list, current_chapter: int) -> list[str]:
    """分级压缩章节摘要，保持上下文常量级（不随章数增长）。

    最近 3 章全文摘要；再往前 7 章一行梗概；更早的章折叠为一行前情提示
    （硬事实由事实台账承载，章节摘要只负责近期连贯性）。
    """
    if not chapters:
        return []
    cur = current_chapter or 0
    recent: list[str] = []
    mid: list[str] = []
    old = 0
    for c in chapters:
        no = c.chapter_no
        title = c.title or ""
        summary = (c.summary or "").strip()
        if no >= cur - 3:
            recent.append(f"- 第 {no} 章《{title}》：{summary}")
        elif no >= cur - 10:
            mid.append(f"- 第 {no} 章《{title}》：{summary[:60]}")
        else:
            old += 1
    lines: list[str] = []
    if old:
        lines.append(f"【更早章节】共 {old} 章，细节已并入事实台账，此处略")
    if mid:
        lines.append("【早前章节梗概】\n" + "\n".join(mid))
    if recent:
        lines.append("【最近章节摘要】\n" + "\n".join(recent))
    return lines


def _fmt_relationships(rels: list) -> str:
    """把人物关系 JSON 转成确定性一行（关系图谱注入，非语义召回）。"""
    out: list[str] = []
    for r in rels:
        if not isinstance(r, dict):
            continue
        target = r.get("target")
        relation = r.get("relation")
        if not target:
            continue
        seg = f"{target}（{relation}）" if relation else target
        if r.get("note"):
            seg += f"：{r['note']}"
        out.append(seg)
    return "；".join(out)


def _build_system(project: NovelProject, ledgers: dict) -> str:
    """组装台账上下文 system 提示（确定性键注入，非语义召回）。"""
    role = _STAGE_ROLES.get(project.current_stage or "", "专业长篇小说作家")
    parts: list[str] = [
        f"你是一名{role}，正在创作《{project.name}》"
        + (f"（题材：{project.genre}）" if project.genre else "")
        + "。你必须严格遵循以下既定设定，保证全书人物、事实、伏笔前后一致，绝不矛盾。"
    ]
    if project.style_anchor:
        parts.append("【风格锚点】" + json.dumps(project.style_anchor, ensure_ascii=False))
    if project.outline:
        parts.append("【全书大纲】" + json.dumps(project.outline, ensure_ascii=False))
    chars = ledgers["characters"]
    if chars:
        lines = "\n".join(
            f"- {c.name}：{c.personality or ''}；能力：{c.abilities or ''}；人物弧线：{c.arc or ''}"
            + (f"；关系：{_fmt_relationships(c.relationships)}" if c.relationships else "")
            for c in chars
        )
        parts.append(f"【人物库】\n{lines}")
    facts = ledgers["facts"]
    if facts:
        lines = "\n".join(f"- {f.fact_key} = {f.value}" for f in facts)
        parts.append(f"【事实台账（硬约束，严禁违反）】\n{lines}")
    foreshadows = ledgers["foreshadows"]
    if foreshadows:
        lines = "\n".join(
            f"- [{'未回收' if f.status == 0 else '已回收'}] {f.name}"
            f"（埋于第 {f.planted_chapter or 0} 章）"
            for f in foreshadows
        )
        parts.append(f"【伏笔台账】\n{lines}")
    chapters = ledgers["chapters"]
    parts.extend(_build_chapter_summaries(chapters, project.current_chapter))
    return "\n\n".join(parts)


async def _load_ledgers(db: AsyncSession, project_id: int) -> dict:
    characters = (
        await db.execute(
            select(NovelCharacter)
            .where(NovelCharacter.project_id == project_id)
            .order_by(NovelCharacter.id)
        )
    ).scalars().all()
    facts = (
        await db.execute(
            select(NovelFact).where(NovelFact.project_id == project_id).order_by(NovelFact.id)
        )
    ).scalars().all()
    foreshadows = (
        await db.execute(
            select(NovelForeshadow)
            .where(NovelForeshadow.project_id == project_id)
            .order_by(NovelForeshadow.id)
        )
    ).scalars().all()
    chapters = (
        await db.execute(
            select(NovelChapter)
            .where(NovelChapter.project_id == project_id)
            .order_by(NovelChapter.chapter_no)
        )
    ).scalars().all()
    return {
        "characters": characters,
        "facts": facts,
        "foreshadows": foreshadows,
        "chapters": chapters,
    }


def _find_fact(ledgers: dict, fact_key: str) -> str | None:
    for f in ledgers["facts"]:
        if f.fact_key == fact_key:
            return f.value
    return None


async def _upsert_fact(
    db: AsyncSession, project_id: int, fact_key: str, value: str, source_chapter: int | None = None
) -> None:
    existing = (
        await db.execute(
            select(NovelFact).where(
                NovelFact.project_id == project_id, NovelFact.fact_key == fact_key
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.value = value
        existing.source_chapter = source_chapter
    else:
        db.add(
            NovelFact(
                project_id=project_id, fact_key=fact_key, value=value, source_chapter=source_chapter
            )
        )


async def _get_chapter(db: AsyncSession, project_id: int, no: int) -> NovelChapter | None:
    return (
        await db.execute(
            select(NovelChapter).where(
                NovelChapter.project_id == project_id, NovelChapter.chapter_no == no
            )
        )
    ).scalar_one_or_none()


async def _upsert_chapter(db: AsyncSession, project_id: int, no: int, **fields: Any) -> None:
    ch = await _get_chapter(db, project_id, no)
    if ch is not None:
        for k, v in fields.items():
            setattr(ch, k, v)
    else:
        db.add(NovelChapter(project_id=project_id, chapter_no=no, **fields))


# ---------------------------------------------------------------------------
# 各环处理函数：返回本轮摘要文本（供 SSE stage_done.summary 回传）
# ---------------------------------------------------------------------------
async def _stage_concept(db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict) -> str:
    user = (
        "请完成【构思】环节：为本书确立核心创意、主题、一句话梗概与主要冲突。"
        '只输出 JSON 对象：{"premise": "...", "theme": "...", "logline": "...", "conflict": "..."}'
    )
    data = await llm_client.chat_json(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=2048,
    )
    if isinstance(data, dict):
        outline = dict(project.outline or {})
        outline.update(data)
        project.outline = outline
        await db.commit()
        await db.refresh(project)
        return json.dumps(data, ensure_ascii=False)
    return "（构思：模型未返回有效 JSON，已跳过）"


async def _stage_deepen(db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict) -> str:
    user = (
        "请完成【深化构思】环节：确定写作风格锚点。"
        '只输出 JSON 对象：{"narrative_person": "第一/第三人称", "pov": "...", '
        '"prose_style": "...", "pacing": "...", "avoid": ["..."]}'
    )
    data = await llm_client.chat_json(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=2048,
    )
    if isinstance(data, dict):
        project.style_anchor = {**(project.style_anchor or {}), **data}
        await db.commit()
        await db.refresh(project)
        return json.dumps(data, ensure_ascii=False)
    return "（深化构思：模型未返回有效 JSON，已跳过）"


async def _stage_characters(db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict) -> str:
    user = (
        "请完成【人物种子】环节：设计 3~5 个主要角色。"
        '只输出 JSON 数组：[{"name": "...", "personality": "...", "abilities": "...", '
        '"arc": "...", "relationships": [{"target": "...", "relation": "...", "note": "..."}]}]'
    )
    data = await llm_client.chat_json(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=2048,
    )
    if isinstance(data, list):
        created = 0
        for item in data:
            if not isinstance(item, dict) or not item.get("name"):
                continue
            db.add(
                NovelCharacter(
                    project_id=project.id,
                    name=str(item["name"]),
                    aliases=item.get("aliases"),
                    personality=item.get("personality"),
                    relationships=item.get("relationships"),
                    abilities=item.get("abilities"),
                    arc=item.get("arc"),
                    facts=item.get("facts"),
                )
            )
            created += 1
        await db.commit()
        return f"已创建 {created} 个角色"
    return "（人物种子：模型未返回有效 JSON 数组，已跳过）"


async def _stage_planning(db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict) -> str:
    user = (
        "请完成【全书规划】环节：给出全书分章大纲（先规划 10 章左右）。"
        '只输出 JSON 对象：{"chapters": [{"no": 1, "title": "...", "summary": "..."}]}'
    )
    data = await llm_client.chat_json(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=2048,
    )
    if isinstance(data, dict):
        outline = dict(project.outline or {})
        chapters = data.get("chapters")
        if isinstance(chapters, list):
            outline["chapters"] = chapters
        project.outline = outline
        await db.commit()
        await db.refresh(project)
        return f"已规划 {len(outline.get('chapters') or [])} 章"
    return "（全书规划：模型未返回有效 JSON，已跳过）"


async def _stage_chapter_outline(
    db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict, chapter: int
) -> str:
    user = (
        f"请完成第 {chapter} 章的【章节框架】：给出本章的场景、冲突、情节推进与伏笔埋设/回收计划。"
        "直接输出文字大纲，不要 JSON。"
    )
    text = await llm_client.chat(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=2048,
    )
    if text:
        await _upsert_fact(db, project.id, f"chapter_{chapter}_outline", text, source_chapter=chapter)
        await db.commit()
        return text
    return "（章节框架：模型无输出）"


async def _stage_review(
    db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict, chapter: int
) -> str:
    draft = await _get_chapter(db, project.id, chapter)
    if draft is None or not draft.content:
        return "（审查：本章草稿不存在，跳过）"
    user = (
        f"请审查第 {chapter} 章正文，检查：1) 是否与事实台账/人物库/伏笔台账矛盾；"
        "2) 文风是否偏离风格锚点；3) 情节是否连贯。若无问题请明确说「无问题」，有问题请逐条列出。\n\n"
        f"正文：\n{draft.content[:6000]}"
    )
    text = await llm_client.chat(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=0.3, max_tokens=2048,
    )
    if text:
        await _upsert_fact(db, project.id, f"chapter_{chapter}_review", text, source_chapter=chapter)
        await db.commit()
        return text
    return "（审查：模型无输出）"


async def _extract_ledgers(
    db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict, chapter: int, content: str
) -> None:
    """定稿后：从正文提取新事实 + 新伏笔，单向写回台账。"""
    user = (
        f"从第 {chapter} 章定稿正文中提取：1) 本章新确立的事实（fact_key 用英文 snake_case，value 用中文）；"
        "2) 本章新埋设的伏笔。只输出 JSON 对象："
        '{"facts": [{"fact_key": "...", "value": "...", "source_chapter": N}], '
        '"foreshadows": [{"name": "...", "form": "...", "planted_chapter": N}]}'
        f"\n\n正文：\n{content[:6000]}"
    )
    data = await llm_client.chat_json(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=0.1, max_tokens=2048,
    )
    if not isinstance(data, dict):
        return
    for f in data.get("facts") or []:
        if isinstance(f, dict) and f.get("fact_key") and f.get("value"):
            await _upsert_fact(
                db, project.id, str(f["fact_key"]), str(f["value"]),
                source_chapter=f.get("source_chapter") or chapter,
            )
    for fs in data.get("foreshadows") or []:
        if isinstance(fs, dict) and fs.get("name"):
            db.add(
                NovelForeshadow(
                    project_id=project.id,
                    name=str(fs["name"]),
                    form=fs.get("form"),
                    planted_chapter=fs.get("planted_chapter") or chapter,
                )
            )
    await db.commit()


async def _stage_finalize(
    db: AsyncSession, project: NovelProject, ledgers: dict, cfg: dict, chapter: int
) -> str:
    draft = await _get_chapter(db, project.id, chapter)
    review = _find_fact(ledgers, f"chapter_{chapter}_review")
    user = (
        f"请完成第 {chapter} 章的【定稿】：结合审查意见修改正文，使其与台账一致、文风统一。"
        "直接输出定稿正文（不要标题、不要任何解释）。"
    )
    if review:
        user += f"\n\n审查意见：\n{review}"
    if draft is not None and draft.content:
        user += f"\n\n草稿：\n{draft.content[:6000]}"
    text = await llm_client.chat(
        [{"role": "system", "content": _build_system(project, ledgers)},
         {"role": "user", "content": user}],
        cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=CHAPTER_MAX_TOKENS,
    )
    if text:
        await _upsert_chapter(db, project.id, chapter, content=text, status=1)
        await db.commit()
        await _extract_ledgers(db, project, ledgers, cfg, chapter, text)
        return f"第 {chapter} 章已定稿（{len(text)} 字）"
    return "（定稿：模型无输出）"


# 非流式环处理函数表（初稿走流式，在 advance() 里特殊处理）
_STAGE_HANDLERS: dict[str, Callable[..., Awaitable[str]]] = {
    "构思": lambda db, p, l, c, ch: _stage_concept(db, p, l, c),
    "深化构思": lambda db, p, l, c, ch: _stage_deepen(db, p, l, c),
    "人物种子": lambda db, p, l, c, ch: _stage_characters(db, p, l, c),
    "全书规划": lambda db, p, l, c, ch: _stage_planning(db, p, l, c),
    "章节框架": _stage_chapter_outline,
    "审查": _stage_review,
    "定稿": _stage_finalize,
}


async def advance(db: AsyncSession, project_id: int) -> AsyncGenerator[dict, None]:
    """推进一环状态机，yield SSE 事件 dict。

    事件类型：
    - {"type": "stage", "stage", "chapter"}      环开始
    - {"type": "delta", "content"}                初稿流式正文片段
    - {"type": "stage_done", "stage", "next_stage", "next_chapter", "summary"}
    - {"type": "done", "next_stage", "next_chapter"}
    - {"type": "error", "content"}
    """
    project = await db.get(NovelProject, project_id)
    if project is None:
        yield {"type": "error", "content": "小说项目不存在"}
        return

    ledgers = await _load_ledgers(db, project_id)
    cfg = await llm_client.resolve_chat_config(db)
    if cfg is None:
        yield {"type": "error", "content": "未配置对话模型（LLM 不可用）"}
        return

    stage = project.current_stage
    chapter = project.current_chapter

    yield {"type": "stage", "stage": stage, "chapter": chapter}

    summary = ""
    if stage == "初稿":
        # 流式生成正文：逐段 yield delta，写库 status=0（草稿）
        system = _build_system(project, ledgers)
        outline_text = _find_fact(ledgers, f"chapter_{chapter}_outline")
        user = f"请撰写第 {chapter} 章正文。"
        if outline_text:
            user += f"\n\n本章框架：\n{outline_text}"
        user += "\n\n要求：1500~3000 字，直接输出正文（不要标题、不要任何解释）。"
        parts: list[str] = []
        async for piece in llm_client.chat_stream(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            cfg=cfg, temperature=NOVEL_TEMPERATURE, max_tokens=CHAPTER_MAX_TOKENS,
        ):
            parts.append(piece)
            yield {"type": "delta", "content": piece}
        content = "".join(parts).strip()
        if content:
            await _upsert_chapter(db, project.id, chapter, content=content, status=0)
            await db.commit()
            summary = f"已生成第 {chapter} 章正文（{len(content)} 字）"
        else:
            summary = "（初稿：模型无输出）"
    else:
        handler = _STAGE_HANDLERS.get(stage)
        if handler is None:
            yield {"type": "error", "content": f"未知环节：{stage}"}
            return
        summary = await handler(db, project, ledgers, cfg, chapter)

    next_stage, next_chapter = _next_pointers(stage, chapter)
    project.current_stage = next_stage
    project.current_chapter = next_chapter
    await db.commit()

    yield {
        "type": "stage_done",
        "stage": stage,
        "next_stage": next_stage,
        "next_chapter": next_chapter,
        "summary": summary,
    }
    yield {"type": "done", "next_stage": next_stage, "next_chapter": next_chapter}
