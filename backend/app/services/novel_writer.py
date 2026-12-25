"""app/services/novel_writer.py —— 「专业写小说」8 环节状态机 + 装配层 + 模型适配层。

方案 A（评审裁决 A）：admin 每环一个端点（校验指针 → 装配必看板 → 调 llm_client →
校验产出 → 落库），AI-Platform 编排壳只当「工具调用者 + 人在环门禁」。

纪律落点：
- ⑨ 状态机归程序：迁移/回退全部由本模块程序裁决，Agent 产出只作输入，不得协商。
- ⑩ 缺字段不启动：产出经 schemas/novel_stage.validate_stage_output 校验，失败打回本环。
- ⑭ 参数按环节注入：STAGE_PARAMS 的温度/思考档/输出上限（§7.1；M1 保守上限，M4 调大）。
- ⑱ 空产出不落库：JSON 环降思考档重试一次，仍空则报错、指针不动。
- G7 并发锁：进程内 asyncio.Lock 按项目粒度（admin 单实例部署可行）。
- ⑬ 主模型按书锁定：main_model 为空时用默认接入配置；引擎不静默换模型（⑰）。
"""
from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    NovelChapter,
    NovelCharacter,
    NovelFact,
    NovelForeshadow,
    NovelProject,
)
from app.schemas.novel_stage import validate_draft_text, validate_stage_output
from app.services import llm_client

STAGE_ORDER = ["构思", "深化构思", "人物种子", "全书规划", "章节框架", "初稿", "审查", "定稿"]
FINISH_STAGE = "全书收束"

# §7.1 参数表：输出上限为 M1 保守值（设计文档理论值 ~49k/~33k/~71k，M4 调大）
STAGE_PARAMS: dict[str, dict[str, Any]] = {
    "构思": {"temperature": 0.7, "effort": "高", "max_tokens": 16000},
    "深化构思": {"temperature": 0.7, "effort": "高", "max_tokens": 16000},
    "人物种子": {"temperature": 0.7, "effort": "轻", "max_tokens": 16000},
    "全书规划": {"temperature": 0.4, "effort": "高", "max_tokens": 16000},
    "章节框架": {"temperature": 0.7, "effort": "高", "max_tokens": 8000},
    "初稿": {"temperature": 0.7, "effort": "中", "max_tokens": 24000},
    "审查": {"temperature": 0.4, "effort": "高", "max_tokens": 8000},
    "定稿": {"temperature": 0.4, "effort": "轻", "max_tokens": 24000},
}

# 规则卡（§3.1）：按环节切片注入，卡片内容即该环的输出契约
RULE_CARDS: dict[str, str] = {
    "构思": "你的身份：创意策划人。只输出 JSON：{theme 主题, logline 一句话梗概, premise 故事前提, conflict 核心冲突}。四字段必填，缺一不可。",
    "深化构思": "你的身份：文风设计师。只输出 JSON：{style_anchor 文风锚点，≥300 字，覆盖叙事口吻/句式节奏/意象风格/感官偏好}。",
    "人物种子": "你的身份：角色塑造师。只输出 JSON：{characters 数组 ≥3 人，每项 name/role/goal/obstacle/arc 必填，personality/relations/belief_note 可选}。relations 必须是「关系名（性质）：说明」格式的确定性关系行，禁止自由文本。示例：{\"characters\":[{\"name\":\"林越\",\"role\":\"主角\",\"goal\":\"为父复仇\",\"obstacle\":\"仇人是师父\",\"arc\":\"从仇恨走向宽恕\",\"personality\":\"隐忍执着\",\"relations\":{\"师父\":\"师徒（仇敌）：杀父之仇\"},\"belief_note\":\"相信父亲死于山贼之手\"}]}",
    "全书规划": "你的身份：故事架构师。只输出 JSON：{main_line 主线, sub_lines 支线数组, chapters 数组[{title,hook 一句话看点}], foreshadows 数组[{name,content,planted_chapter,recycle_plan}]}。伏笔必须写明埋设章与回收计划。示例：{\"main_line\":\"少年为父复仇\",\"sub_lines\":[\"师门内斗\"],\"chapters\":[{\"title\":\"第1章 雨夜遗物\",\"hook\":\"主角发现父亲遗物\"}],\"foreshadows\":[{\"name\":\"玉佩裂纹\",\"content\":\"父亲遗物玉佩有裂纹\",\"planted_chapter\":1,\"recycle_plan\":\"第10章揭示裂纹来历\"}]}",
    "章节框架": "你的身份：情节设计师。只输出 JSON：{title, hook 本章看点, climax 戏眼, goal 目标, conflict 冲突, turn 转折, suspense 悬念, foreshadow_plan 本场伏笔安排, deviation_note 偏离大纲原因}。四元组（goal/conflict/turn/suspense）必填；偏离大纲必须显式写 deviation_note。",
    "初稿": "你的身份：小说家。只输出第 N 章正文纯文本，≥500 字。禁止输出 JSON、禁止加任何解释或标记。正文纯文本，不负责修改设定。",
    "审查": "你的身份：审稿编辑（独立批判人格）。只输出 JSON：{verdict 通过/返修, issues 数组[{problem,position,severity 高/中/低,suggestion}]}。只提问题不改稿；审查独立于初稿，不可对同一份稿手下留情。",
    "定稿": "你的身份：定稿作家。基于原稿与审查问题清单独立修订（新上下文，禁止沿用审查语气）。只输出 JSON：{content 修订后全文, chapter_summary 一句话梗概, new_facts 数组[{fact_key,content,fact_type}], new_foreshadows 数组[{name,content,planted_chapter}], recycled_foreshadows 数组[{name,recycled_note}], belief_changes 数组[{fact_key,content,character 角色名（可空）}]}。belief_changes 是本章确立/改变的角色私有信念：必须写明持有者角色名；同一主题不同角色可以各持矛盾信念（各自一条）。new_* 可为空数组。示例：{\"content\":\"修订后正文（≥500字）\",\"chapter_summary\":\"本章一句话\",\"new_facts\":[],\"new_foreshadows\":[],\"recycled_foreshadows\":[],\"belief_changes\":[{\"fact_key\":\"父亲之死真相\",\"content\":\"林昭相信父亲死于山贼之手\",\"character\":\"林昭\"}]}",
}

_STAGE_TASKS: dict[str, str] = {
    "构思": "根据用户想法与必看板，完成小说构思。只输出 JSON，不要任何解释。",
    "深化构思": "根据已确认的构思与必看板，产出文风锚点。只输出 JSON。",
    "人物种子": "根据构思与文风锚点，产出核心人物卡。只输出 JSON。",
    "全书规划": "根据构思/人物/文风，产出全书规划（章节目录+伏笔清单）。只输出 JSON。",
    "章节框架": "为第 {chapter_no} 章产出章节框架（四元组）。只输出 JSON。",
    "初稿": "严格按必看板与本章框架撰写第 {chapter_no} 章正文。",
    "审查": "以独立批判人格审查第 {chapter_no} 章初稿，输出逐条问题清单。只输出 JSON。",
    "定稿": "基于第 {chapter_no} 章原稿与审查问题清单独立修订，输出修订全文与台账增量。只输出 JSON。",
}

# 章节阶段（需要章号与章节台账的阶段）
CHAPTER_STAGES = {"章节框架", "初稿", "审查", "定稿"}

_LOCKS: dict[int, asyncio.Lock] = {}


def _project_lock(project_id: int) -> asyncio.Lock:
    """G7：进程内按项目粒度的并发锁（admin 单实例部署）。"""
    return _LOCKS.setdefault(project_id, asyncio.Lock())


async def _get_project(db: AsyncSession, project_id: int) -> NovelProject | None:
    return await db.get(NovelProject, project_id)


async def _load_ledgers(db: AsyncSession, project_id: int) -> dict[str, Any]:
    """加载四本台账：人物卡/事实（含全书规划）/伏笔/章节。"""
    characters = (
        (await db.execute(
            select(NovelCharacter).where(NovelCharacter.project_id == project_id)
            .order_by(NovelCharacter.id)
        )).scalars().all()
    )
    facts = (
        (await db.execute(
            select(NovelFact).where(NovelFact.project_id == project_id).order_by(NovelFact.id)
        )).scalars().all()
    )
    foreshadows = (
        (await db.execute(
            select(NovelForeshadow).where(NovelForeshadow.project_id == project_id)
            .order_by(NovelForeshadow.id)
        )).scalars().all()
    )
    chapters = (
        (await db.execute(
            select(NovelChapter).where(NovelChapter.project_id == project_id)
            .order_by(NovelChapter.chapter_no)
        )).scalars().all()
    )
    return {"characters": characters, "facts": facts, "foreshadows": foreshadows, "chapters": chapters}


async def _get_plan(db: AsyncSession, project_id: int) -> dict:
    """读取全书规划（存于 fact_key='全书规划' 的确定性事实）。"""
    row = (
        await db.execute(
            select(NovelFact).where(
                NovelFact.project_id == project_id, NovelFact.fact_key == "全书规划"
            )
        )
    ).scalar_one_or_none()
    if not row:
        return {}
    try:
        data = json.loads(row.content or "{}")
        return data if isinstance(data, dict) else {}
    except (ValueError, TypeError):
        return {}


async def _get_chapter(db: AsyncSession, project_id: int, chapter_no: int) -> NovelChapter | None:
    return (
        await db.execute(
            select(NovelChapter).where(
                NovelChapter.project_id == project_id, NovelChapter.chapter_no == chapter_no
            )
        )
    ).scalar_one_or_none()


def _as_int(value, default: int = 0) -> int:
    """容错整数解析（LLM 可能回传字符串/浮点/空值）。"""
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return default


def _parse_fact_type(value) -> int:
    """容错解析 fact_type：0 世界事实 / 1 角色私有信念 / 2 假设分支；LLM 可能回传字符串标签。"""
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (int, float)):
        return max(0, min(2, int(value)))
    if isinstance(value, str):
        s = value.strip()
        if s in {"0", "1", "2"}:
            return int(s)
        if "信念" in s or "认知" in s:
            return 1
        if "假设" in s or "分支" in s:
            return 2
    return 0


async def _get_or_create_chapter(db: AsyncSession, project_id: int, chapter_no: int) -> NovelChapter:
    row = await _get_chapter(db, project_id, chapter_no)
    if row is None:
        row = NovelChapter(project_id=project_id, chapter_no=chapter_no)
        db.add(row)
        await db.flush()
    return row


async def _upsert_fact(
    db: AsyncSession,
    project_id: int,
    fact_key: str,
    content: str,
    *,
    fact_type: int = 0,
    source_character_id: int | None = None,
    source_span: str | None = None,
    belief_status: int = 0,
) -> NovelFact:
    row = (
        await db.execute(
            select(NovelFact).where(
                NovelFact.project_id == project_id, NovelFact.fact_key == fact_key
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = NovelFact(
            project_id=project_id, fact_key=fact_key, content=content,
            fact_type=fact_type, source_character_id=source_character_id,
            source_span=source_span, belief_status=belief_status,
        )
        db.add(row)
    else:
        row.content = content
        row.fact_type = fact_type
        row.source_character_id = source_character_id
        row.source_span = source_span
        row.belief_status = belief_status
    await db.flush()
    return row


def _belief_fact_key(fact_key: str, character: str | None) -> str:
    """信念事实键归一（M2）：同主题不同角色 → 「主题@角色」共存；同主题同角色幂等覆盖。

    这样「父亲之死真相@林昭」「父亲之死真相@苏青梧」可以各自持有互相矛盾的内容，
    矛盾检测按 @ 前缀主题分组。
    """
    key = (fact_key or "").strip()
    if character and key and not key.endswith(f"@{character}"):
        key = f"{key}@{character}"
    return key


async def _resolve_character_id(db: AsyncSession, project_id: int, name: str) -> int | None:
    """按角色名精确匹配人物卡，返回 id；未命中返回 None。"""
    row = (
        await db.execute(
            select(NovelCharacter.id).where(
                NovelCharacter.project_id == project_id, NovelCharacter.name == name.strip()
            )
        )
    ).scalar_one_or_none()
    return row


async def _upsert_character(db: AsyncSession, project_id: int, c: Any) -> NovelCharacter:
    row = (
        await db.execute(
            select(NovelCharacter).where(
                NovelCharacter.project_id == project_id, NovelCharacter.name == c.name
            )
        )
    ).scalar_one_or_none()
    payload = dict(
        role=c.role, goal=c.goal, obstacle=c.obstacle, arc=c.arc,
        personality=c.personality, relations=c.relations, belief_note=c.belief_note,
    )
    if row is None:
        row = NovelCharacter(project_id=project_id, name=c.name, **payload)
        db.add(row)
    else:
        for k, v in payload.items():
            setattr(row, k, v)
    await db.flush()
    return row


async def _upsert_foreshadow(
    db: AsyncSession,
    project_id: int,
    name: str,
    content: str | None,
    planted_chapter: int,
) -> NovelForeshadow:
    row = (
        await db.execute(
            select(NovelForeshadow).where(
                NovelForeshadow.project_id == project_id, NovelForeshadow.name == name
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = NovelForeshadow(
            project_id=project_id, name=name, content=content, planted_chapter=planted_chapter
        )
        db.add(row)
    else:
        row.content = content
        row.planted_chapter = planted_chapter
    await db.flush()
    return row


def _build_board(
    project: NovelProject,
    ledgers: dict[str, Any],
    stage: str,
    chapter_no: int,
    instruction: str = "",
) -> str:
    """装配层：每环调用前重建必看板（§6.1，M1 精简版）。

    锚点（①⑤ + 文风/主线/伏笔）置顶且永不压缩；聊天历史由端点侧控制（≤25 条）。
    """
    facts = {f.fact_key: f for f in ledgers["facts"]}
    lines: list[str] = []
    lines.append(f"# 小说创作必看板（{stage} 环节）")
    lines.append(f"书名《{project.name}》｜题材：{project.genre or '未定'}｜当前：第 {chapter_no} 章")
    lines.append(f"用户本轮指令：{instruction.strip() or '（无，按状态机推进）'}")

    # ① 全书核心看点（恒定锚点）
    lines.append("## ① 全书核心看点")
    lines.append(f"主题：{project.theme or '未定'}")
    lines.append(f"文风锚点：{project.style_anchor or '未定'}")
    for key in ("一句话梗概", "故事前提", "核心冲突"):
        f = facts.get(key)
        if f:
            lines.append(f"{key}：{f.content}")

    # 全书规划（大纲+主线，fact 存 JSON）
    plan_fact = facts.get("全书规划")
    if plan_fact:
        lines.append(f"## 全书规划\n{plan_fact.content}")

    # ② 本章看点 + 框架 + 伏笔兑现进度
    if stage in CHAPTER_STAGES and chapter_no > 0:
        ch = next((c for c in ledgers["chapters"] if c.chapter_no == chapter_no), None)
        if ch and ch.outline:
            o = ch.outline or {}
            lines.append(
                f"## ② 本章框架（第 {chapter_no} 章）\n标题：{o.get('title', '')}\n"
                f"看点：{o.get('hook', '')}\n戏眼：{o.get('climax', '')}\n"
                f"四元组——目标：{o.get('goal', '')}｜冲突：{o.get('conflict', '')}｜"
                f"转折：{o.get('turn', '')}｜悬念：{o.get('suspense', '')}"
            )
            if o.get("foreshadow_plan"):
                lines.append(f"本场伏笔安排：{o['foreshadow_plan']}")
            if o.get("deviation_note"):
                lines.append(f"⚠️ 偏离大纲原因：{o['deviation_note']}")
        if ch and ch.review_note:
            rv = ch.review_note or {}
            lines.append(f"审查结论：{rv.get('verdict', '')}")
            for i in rv.get("issues", []):
                lines.append(
                    f"- [{i.get('severity', '')}] {i.get('problem', '')}"
                    f"（{i.get('position', '')}）建议：{i.get('suggestion', '')}"
                )
    open_fs = [f for f in ledgers["foreshadows"] if f.status == 0]
    if open_fs:
        lines.append("## ② 未回收伏笔（开放线索，必须推进或回收）")
        for f in open_fs:
            lines.append(f"- {f.name}（第 {f.planted_chapter} 章埋设）：{f.content or ''}")

    # ⑤ 上一章结尾语感锚（锚点，永不压缩）
    done = [c for c in ledgers["chapters"] if c.status == 1 and c.chapter_no < chapter_no]
    if done:
        pc = done[-1]
        tail = (pc.content or "").strip()
        if len(tail) > 200:
            tail = tail[-200:]
        lines.append(f"## ⑤ 上一章（第 {pc.chapter_no} 章）结尾语感锚\n{tail}")

    # ⑥ 人设切片
    if ledgers["characters"]:
        lines.append("## ⑥ 人物卡（本场相关全部人物）")
        for c in ledgers["characters"]:
            rel = json.dumps(c.relations or {}, ensure_ascii=False) if c.relations else "无"
            lines.append(
                f"- {c.name}（{c.role or '配角'}）：目标={c.goal or ''}｜障碍={c.obstacle or ''}｜"
                f"弧线={c.arc or ''}｜性格={c.personality or ''}｜关系={rel}｜信念备注={c.belief_note or ''}"
            )

    # ⑧ 图谱记忆块：已确认世界事实（确定性键直查，纪律⑧）
    reserved = {"全书规划", "一句话梗概", "故事前提", "核心冲突"}
    world = [f for f in ledgers["facts"] if f.fact_type == 0 and f.belief_status == 0 and f.fact_key not in reserved]
    if world:
        lines.append("## ⑧ 已确认世界事实")
        for f in world[:40]:
            lines.append(f"- {f.fact_key}：{f.content}")

    # ⑧b 角色私有信念视图（M2）：按角色归属，允许互相矛盾——写作时按各角色视角使用
    beliefs = [f for f in ledgers["facts"] if f.fact_type == 1 and f.belief_status == 0]
    if beliefs:
        lines.append("## ⑧b 角色私有信念（各角色各自的认知，可互相矛盾）")
        for f in beliefs[:40]:
            owner = next(
                (c.name for c in ledgers["characters"] if c.id == f.source_character_id), "未知角色"
            )
            lines.append(f"- {owner} 相信「{f.fact_key}」：{f.content}")

    return "\n".join(lines)


def _stage_messages(
    stage: str,
    board: str,
    chapter_no: int,
    ledgers: dict[str, Any],
    instruction: str = "",
) -> list[dict]:
    """构建环节调用消息：system = 必看板 + 规则切片；user = 环节任务。"""
    system = f"{board}\n\n## ⑦ 规则切片\n{RULE_CARDS[stage]}"
    task = _STAGE_TASKS[stage].format(chapter_no=chapter_no)
    if stage == "审查":
        ch = next((c for c in ledgers["chapters"] if c.chapter_no == chapter_no), None)
        if ch and ch.content:
            task += f"\n\n## 待审查初稿全文（第 {chapter_no} 章）\n{ch.content}"
    if stage == "定稿":
        ch = next((c for c in ledgers["chapters"] if c.chapter_no == chapter_no), None)
        if ch:
            if ch.content:
                task += f"\n\n## 原稿全文（第 {chapter_no} 章）\n{ch.content}"
            if ch.review_note:
                task += f"\n\n## 审查问题清单（逐条解决，解决不了的说明理由）\n{json.dumps(ch.review_note, ensure_ascii=False)}"
    return [{"role": "system", "content": system}, {"role": "user", "content": task}]


async def _run_json_stage(
    db: AsyncSession,
    project: NovelProject,
    stage: str,
    board: str,
    chapter_no: int,
    ledgers: dict[str, Any],
    instruction: str = "",
) -> dict[str, Any]:
    """JSON 环执行：调 LLM → 校验产出；纪律⑱ 空产出降思考档重试一次。"""
    params = STAGE_PARAMS[stage]
    # 裁决 A：小说创作固定本地 Ollama；主模型按书锁定（纪律⑬）
    cfg = await llm_client.resolve_chat_config(db, model=project.main_model, prefer_provider="ollama")
    if cfg is None:
        return {"ok": False, "error": "未配置可用对话模型（llm_provider）"}
    effort = llm_client.REASONING_EFFORT_MAP.get(params["effort"])
    last_err: str | None = None
    for attempt in range(2):
        temp = params["temperature"] if attempt == 0 else max(0.0, params["temperature"] - 0.2)
        eff = effort if attempt == 0 else None
        messages = _stage_messages(stage, board, chapter_no, ledgers, instruction)
        data = await llm_client.chat_json(
            messages, cfg=cfg, temperature=temp,
            max_tokens=params["max_tokens"], timeout=300.0, reasoning_effort=eff,
        )
        if data is None:
            last_err = "模型未返回有效 JSON"
            continue
        ok, err, model = validate_stage_output(stage, data)
        if ok:
            return {"ok": True, "model": model}
        last_err = err
    return {"ok": False, "error": f"{stage} 产出未通过校验（已降档重试一次）：{last_err}"}


async def _write_stage_output(
    db: AsyncSession,
    project: NovelProject,
    stage: str,
    model: Any,
) -> str:
    """环节产出落库（按环节分写回策略），返回给用户的摘要。"""
    chapter_no = project.current_chapter
    if stage == "构思":
        project.theme = model.theme
        await _upsert_fact(db, project.id, "一句话梗概", model.logline)
        await _upsert_fact(db, project.id, "故事前提", model.premise)
        await _upsert_fact(db, project.id, "核心冲突", model.conflict)
        return f"构思完成：主题「{model.theme}」｜梗概 {len(model.logline)} 字｜冲突 {len(model.conflict)} 字"
    if stage == "深化构思":
        project.style_anchor = model.style_anchor
        return f"文风锚点完成（{len(model.style_anchor)} 字）"
    if stage == "人物种子":
        for c in model.characters:
            await _upsert_character(db, project.id, c)
        names = "、".join(c.name for c in model.characters)
        return f"人物种子完成：{len(model.characters)} 个核心人物（{names}）已入台账"
    if stage == "全书规划":
        payload = {
            "main_line": model.main_line,
            "sub_lines": model.sub_lines,
            "chapters": [c.model_dump() for c in model.chapters],
        }
        await _upsert_fact(db, project.id, "全书规划", json.dumps(payload, ensure_ascii=False))
        for f in model.foreshadows:
            await _upsert_foreshadow(db, project.id, f.name, f.content, f.planted_chapter)
        return f"全书规划完成：{len(model.chapters)} 章大纲 + {len(model.foreshadows)} 条伏笔已入台账"
    if stage == "章节框架":
        ch = await _get_or_create_chapter(db, project.id, chapter_no)
        ch.title = model.title
        ch.outline = model.model_dump()
        ch.status = 0
        return f"第 {chapter_no} 章框架完成：看点「{model.hook[:40]}」"
    if stage == "审查":
        ch = await _get_or_create_chapter(db, project.id, chapter_no)
        ch.review_note = model.model_dump()
        return f"审查完成：结论「{model.verdict}」（{len(model.issues)} 条问题）"
    if stage == "定稿":
        ch = await _get_or_create_chapter(db, project.id, chapter_no)
        ch.content = model.content
        ch.status = 1
        ch.summary = model.chapter_summary
        ch.tokens = len(model.content)
        span = f"第 {chapter_no} 章·定稿"
        for f in model.new_facts:
            await _upsert_fact(
                db, project.id, f.get("fact_key", ""), f.get("content", ""),
                fact_type=_parse_fact_type(f.get("fact_type")), source_span=span,
            )
        for f in model.new_foreshadows:
            await _upsert_foreshadow(
                db, project.id, f.get("name", ""), f.get("content"),
                _as_int(f.get("planted_chapter"), chapter_no),
            )
        for f in model.recycled_foreshadows:
            row = (
                await db.execute(
                    select(NovelForeshadow).where(
                        NovelForeshadow.project_id == project.id,
                        NovelForeshadow.name == f.get("name", ""),
                    )
                )
            ).scalar_one_or_none()
            if row:
                row.status = 1
                row.recycled_chapter = chapter_no
                row.recycled_note = f.get("recycled_note")
        for bc in model.belief_changes:
            char_id = await _resolve_character_id(db, project.id, bc.character) if bc.character else None
            key = _belief_fact_key(bc.fact_key, bc.character)
            await _upsert_fact(
                db, project.id, key, bc.content,
                fact_type=1, source_character_id=char_id, source_span=span, belief_status=0,
            )
        return (
            f"第 {chapter_no} 章定稿完成（{len(model.content)} 字）｜"
            f"写回台账：新事实 {len(model.new_facts)} 条、新伏笔 {len(model.new_foreshadows)} 条、"
            f"回收伏笔 {len(model.recycled_foreshadows)} 条、信念变化 {len(model.belief_changes)} 条"
        )
    return f"{stage} 完成"


async def run_stage(
    db: AsyncSession,
    project: NovelProject,
    stage: str,
    instruction: str = "",
) -> dict[str, Any]:
    """非流式环的统一入口：状态机校验 → 装配 → 执行 → 校验 → 落库。"""
    if stage not in STAGE_ORDER:
        return {"ok": False, "error": f"未知环节：{stage}（合法：{'/'.join(STAGE_ORDER)}）"}
    if stage == "初稿":
        return {"ok": False, "error": "初稿走流式端点（run_draft_stream）"}
    if project.current_stage != stage:
        return {
            "ok": False,
            "error": f"状态机校验失败：当前环节是「{project.current_stage}」，不能执行「{stage}」（纪律⑨：环节迁移由程序裁决）",
        }
    async with _project_lock(project.id):
        ledgers = await _load_ledgers(db, project.id)
        board = _build_board(project, ledgers, stage, project.current_chapter, instruction)
        result = await _run_json_stage(db, project, stage, board, project.current_chapter, ledgers, instruction)
        if not result["ok"]:
            return result
        summary = await _write_stage_output(db, project, stage, result["model"])
        return {
            "ok": True,
            "stage": stage,
            "chapter": project.current_chapter,
            "summary": summary,
            "data": result["model"].model_dump(),
        }


async def run_draft_stream(
    db: AsyncSession,
    project: NovelProject,
    instruction: str = "",
) -> AsyncGenerator[dict[str, Any], None]:
    """初稿环：流式执行。yield 事件 {type: delta|stage_done|error, ...}。

    纪律⑱：首轮流式产出字数不足时降思考档重试一次（重试轮不逐段外发，成功后一次性补发）。
    """
    stage = "初稿"
    if project.current_stage != stage:
        yield {"type": "error", "content": f"状态机校验失败：当前环节是「{project.current_stage}」，不能执行「初稿」"}
        return
    async with _project_lock(project.id):
        params = STAGE_PARAMS[stage]
        # 裁决 A：小说创作固定本地 Ollama；主模型按书锁定（纪律⑬）
        cfg = await llm_client.resolve_chat_config(db, model=project.main_model, prefer_provider="ollama")
        if cfg is None:
            yield {"type": "error", "content": "未配置可用对话模型（llm_provider）"}
            return
        ledgers = await _load_ledgers(db, project.id)
        board = _build_board(project, ledgers, stage, project.current_chapter, instruction)
        chapter_no = project.current_chapter
        effort = llm_client.REASONING_EFFORT_MAP.get(params["effort"])

        for attempt in range(2):
            temp = params["temperature"] if attempt == 0 else max(0.0, params["temperature"] - 0.2)
            eff = effort if attempt == 0 else None
            messages = _stage_messages(stage, board, chapter_no, ledgers, instruction)
            chunks: list[str] = []
            async for piece in llm_client.chat_stream(
                messages, cfg=cfg, temperature=temp,
                max_tokens=params["max_tokens"], timeout=600.0, reasoning_effort=eff,
            ):
                chunks.append(piece)
                if attempt == 0:
                    yield {"type": "delta", "content": piece}
            text = "".join(chunks)
            ok, err = validate_draft_text(text)
            if ok:
                ch = await _get_or_create_chapter(db, project.id, chapter_no)
                ch.content = text
                ch.status = 0
                ch.tokens = len(text)
                yield {
                    "type": "stage_done",
                    "stage": stage,
                    "chapter": chapter_no,
                    "summary": f"初稿完成（{len(text)} 字）",
                    "content": text,
                }
                return
            # 降档重试：不再逐段外发，直接二次生成
            if attempt == 1:
                yield {"type": "error", "content": f"初稿两次产出均未达标（{err}），按纪律⑱不落库、指针不动"}
                return


def _next_pointers(project: NovelProject) -> tuple[str, int]:
    """状态机正向迁移（纪律⑨：纯函数、程序裁决）。"""
    stage = project.current_stage
    ch = project.current_chapter
    if stage == "构思":
        return "深化构思", ch
    if stage == "深化构思":
        return "人物种子", ch
    if stage == "人物种子":
        return "全书规划", ch
    if stage == "全书规划":
        return "章节框架", (ch or 0) + 1
    if stage == "章节框架":
        return "初稿", ch
    if stage == "初稿":
        return "审查", ch
    if stage == "定稿":
        return "章节框架", ch + 1
    return stage, ch  # 审查/收束由 advance 内联处理


def _route_reject(reason: str) -> str:
    """用户打回路由（§8.3）：按关键词程序裁决回退目标环。"""
    r = reason or ""
    if "角色" in r or "人物" in r or "人设" in r:
        return "人物种子"
    if "设定" in r or "矛盾" in r or "大纲" in r or "背景" in r:
        if "章" in r:
            return "章节框架"
        return "全书规划"
    if "情节" in r or "走向" in r or "剧情" in r or "框架" in r or "看点" in r or "悬念" in r:
        return "章节框架"
    if "风格" in r or "文风" in r or "文笔" in r or "节奏" in r:
        return "深化构思"
    return "初稿"


async def _advance_guard(db: AsyncSession, project: NovelProject) -> str:
    """推进前校验当前环节的必需产出（纪律⑩：缺字段不启动）。返回缺项描述，空串=通过。"""
    stage, ch = project.current_stage, project.current_chapter
    if stage == "构思":
        if not project.theme:
            return "构思产物（主题）"
    elif stage == "深化构思":
        if not project.style_anchor:
            return "深化构思产物（风格锚点）"
    elif stage == "人物种子":
        cnt = (
            await db.execute(
                select(func.count()).select_from(NovelCharacter).where(
                    NovelCharacter.project_id == project.id
                )
            )
        ).scalar() or 0
        if cnt == 0:
            return "人物种子产物（人物卡）"
    elif stage == "全书规划":
        if not await _get_plan(db, project.id):
            return "全书规划产物（大纲与伏笔）"
    elif stage in ("章节框架", "初稿", "审查", "定稿"):
        row = await _get_chapter(db, project.id, ch)
        if stage == "章节框架" and not (row and row.outline):
            return f"第 {ch} 章框架"
        if stage == "初稿" and not (row and row.content):
            return f"第 {ch} 章初稿正文"
        if stage == "审查" and not (row and row.review_note):
            return f"第 {ch} 章审查结论"
        if stage == "定稿" and not (row and row.status == 1 and row.content):
            return f"第 {ch} 章定稿正文"
    return ""


async def advance(db: AsyncSession, project: NovelProject, force: bool = False) -> dict[str, Any]:
    """人在环确认后的正向推进；审查环依据 verdict 分支（force=True 人为强制通过）；定稿环做完结判定。"""
    stage = project.current_stage
    ch = project.current_chapter
    missing = await _advance_guard(db, project)
    if missing:
        return {
            "ok": False,
            "error": f"当前环节「{stage}」缺少必需产出：{missing}（纪律⑩：缺字段不启动）",
            "stage": stage,
            "chapter": ch,
        }
    if stage == "审查":
        row = await _get_chapter(db, project.id, ch)
        verdict = ((row.review_note or {}) if row else {}).get("verdict")
        if verdict == "通过" or force:
            nxt, nch = "定稿", ch
        else:
            nxt, nch = "初稿", ch  # 审查不通过 → 返修
    elif stage == "定稿":
        plan = await _get_plan(db, project.id)
        total = len(plan.get("chapters", [])) if plan else 0
        if total and ch >= total:
            nxt, nch = FINISH_STAGE, ch
            project.status = 0
        else:
            nxt, nch = "章节框架", ch + 1
    elif stage == FINISH_STAGE:
        return {"ok": True, "stage": stage, "chapter": ch, "finished": True}
    else:
        nxt, nch = _next_pointers(project)
    project.current_stage = nxt
    project.current_chapter = nch
    return {"ok": True, "stage": nxt, "chapter": nch, "finished": nxt == FINISH_STAGE}


async def reject(db: AsyncSession, project: NovelProject, reason: str) -> dict[str, Any]:
    """用户打回：按原因路由到目标环起点（指针回退）。"""
    target = _route_reject(reason)
    project.current_stage = target
    return {"ok": True, "stage": target, "chapter": project.current_chapter, "reason": reason}
