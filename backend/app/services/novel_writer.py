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
import time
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
from app.schemas.novel_stage import (
    validate_draft_text,
    validate_extract_output,
    validate_stage_output,
)
from app.services import llm_client

STAGE_ORDER = ["构思", "深化构思", "人物种子", "全书规划", "章节框架", "初稿", "审查", "定稿"]
FINISH_STAGE = "全书收束"

# §7.1 参数表（M4 按模型族归一后的输出上限：~49k 字符环 → 24000 tokens 等）
STAGE_PARAMS: dict[str, dict[str, Any]] = {
    "构思": {"temperature": 0.7, "effort": "高", "max_tokens": 24000},
    "深化构思": {"temperature": 0.7, "effort": "高", "max_tokens": 24000},
    "人物种子": {"temperature": 0.7, "effort": "轻", "max_tokens": 24000},
    "全书规划": {"temperature": 0.4, "effort": "高", "max_tokens": 24000},
    "章节框架": {"temperature": 0.7, "effort": "高", "max_tokens": 16000},
    "初稿": {"temperature": 0.7, "effort": "中", "max_tokens": 24000},
    "审查": {"temperature": 0.4, "effort": "高", "max_tokens": 16000},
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
    "定稿": "你的身份：定稿作家。基于原稿与审查问题清单独立修订（新上下文，禁止沿用审查语气）。只输出 JSON：{content 修订后全文（≥500 字）, emotion_value 本章情感基调整数 -5..+5（-5 极度压抑绝望、0 中性、+5 极度高扬圆满）}。台账增量（新事实/伏笔/信念变化）不在此环节输出，由后续台账抽取通道单独处理。示例：{\"content\":\"修订后正文（≥500字）\",\"emotion_value\":1}",
}

# M4 台账抽取规则卡（0.1/关 低随机通道）：只抽不改，输出契约独立于定稿正文
EXTRACT_RULE_CARD = (
    "你的身份：台账抽取器（0.1 低温/关闭思考的确定性通道）。"
    "基于给定正文，只输出 JSON：{chapter_summary 本章一句话梗概, new_facts 数组"
    "[{fact_key 确定性键（≤64字）, content 事实内容, fact_type 整数（0=世界事实/1=角色私有信念/2=假设分支，"
    "默认0）}], new_foreshadows 数组[{name 伏笔名, content 内容, planted_chapter 埋设章号}], "
    "recycled_foreshadows 数组[{name 本章已回收的伏笔名, recycled_note 回收说明}], "
    "belief_changes 数组[{fact_key 确定性键, content 该角色相信的版本, character 持有者角色名（可空）}], "
    "emotion_value 本章情感基调 -5..+5（与定稿一致）}。"
    "铁律：①不创作、不改写正文，只抽取正文中已确立的信息；②fact_key 与已有键同主题时必须复用同名键"
    "（覆盖式写回，禁止同义新键）；③belief_changes 同一主题不同角色各写一条（允许互相矛盾）；"
    "④new_foreshadows 只收本章新埋设、正文中确有伏笔苗头的线索；⑤recycled_foreshadows 只收本章明确兑现的伏笔；"
    "⑥无对应产出时给空数组，禁止编造。"
)

_STAGE_TASKS: dict[str, str] = {
    "构思": "根据用户想法与必看板，完成小说构思。只输出 JSON，不要任何解释。",
    "深化构思": "根据已确认的构思与必看板，产出文风锚点。只输出 JSON。",
    "人物种子": "根据构思与文风锚点，产出核心人物卡。只输出 JSON。",
    "全书规划": "根据构思/人物/文风，产出全书规划（章节目录+伏笔清单）。只输出 JSON。",
    "章节框架": "为第 {chapter_no} 章产出章节框架（四元组）。只输出 JSON。",
    "初稿": "严格按必看板与本章框架撰写第 {chapter_no} 章正文。",
    "审查": "以独立批判人格审查第 {chapter_no} 章初稿，输出逐条问题清单。只输出 JSON。",
    "定稿": "基于第 {chapter_no} 章原稿与审查问题清单独立修订，输出修订全文与情感值。只输出 JSON（content+emotion_value）。",
}

# 章节阶段（需要章号与章节台账的阶段）
CHAPTER_STAGES = {"章节框架", "初稿", "审查", "定稿"}

# M3 常量：层级聚合/原子闭包/打回重写
VOLUME_SIZE = 5                    # 每 5 章一卷，卷末生成卷摘要（层级聚合）
MEMORY_BUDGET = 4000               # planned reconstruction 记忆块字符预算
STALE_FORESHADOW_CHAPTERS = 20     # 开放线索超过该章数未回收 → 闭包警告
MAX_REVISIONS = 3                  # 返修重写次数上限，达到后强制通过（防不收敛）
AGGREGATE_FACT_TYPE = 3            # 聚合/闭包节点 fact_type（程序写入，不进四视图）

# M4 常量：模型适配层
EXTRACT_PARAMS = {"temperature": 0.1, "effort": "关", "max_tokens": 4096}  # 台账抽取独立通道（纪律⑫）
MAX_CONSECUTIVE_FAILURES = 3       # 连续模型失败 ≥3 次 → 熔断（纪律⑰）
BREAKER_WINDOW = 300.0             # 熔断窗口 5 分钟，到期半开自动放行（自愈）

# 熔断器状态：project_id -> (连续失败次数, 首次失败时间戳)；进程内（重启即复位）
_failure_states: dict[int, tuple[int, float]] = {}


def _breaker_check(project_id: int) -> str | None:
    """熔断检查：返回阻断原因；窗口到期自动半开放行并复位计数（自愈）。"""
    state = _failure_states.get(project_id)
    if not state:
        return None
    count, first = state
    if count >= MAX_CONSECUTIVE_FAILURES:
        elapsed = time.time() - first
        if elapsed < BREAKER_WINDOW:
            remain = int(BREAKER_WINDOW - elapsed)
            return (
                f"模型连续失败 {count} 次，已熔断（纪律⑰：不静默换模型/不无限重试）。"
                f"约 {remain} 秒后自动放行重试；请先检查模型接入配置（admin → 模型管理）。"
            )
        _failure_states.pop(project_id, None)
    return None


def _breaker_fail(project_id: int) -> None:
    count, _first = _failure_states.get(project_id, (0, time.time()))
    _failure_states[project_id] = (count + 1, time.time())


def _breaker_reset(project_id: int) -> None:
    _failure_states.pop(project_id, None)


async def _resolve_stage_cfg(
    db: AsyncSession, project: NovelProject, stage: str
) -> dict[str, Any] | None:
    """M4 模型族归一：按环节解析接入配置。

    - 审查环节：review_model 临时异模型（纪律⑬ 唯一允许的环节）；空则主模型。
    - 其余环节：主模型按书锁定（main_model），no_env_fallback=True——配置缺失返回 None，
      由调用方显式报错（纪律⑰ 不静默换模型）。
    - main_model 为空的遗留项目：回退默认 Ollama（裁决 A）。
    """
    if stage == "审查" and project.review_model:
        return await llm_client.resolve_chat_config(
            db, model=project.review_model, no_env_fallback=True, exact_only=True
        )
    if project.main_model:
        return await llm_client.resolve_chat_config(
            db, model=project.main_model, no_env_fallback=True, exact_only=True
        )
    return await llm_client.resolve_chat_config(db, prefer_provider="ollama")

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


def _planned_reconstruction(
    ledgers: dict[str, Any],
    chapter_no: int,
    budget: int = MEMORY_BUDGET,
) -> str:
    """M3 计划性重建（planned reconstruction）：按 token 预算检索图谱记忆。

    检索顺序 = 确定性键直查（聚合结论→本章确立事实→本章伏笔）→ 时间近邻
    （近 3 章事实→近 3 章定稿摘要）；预算耗尽即止。聚合结论体积小、信息密度
    高，恒入；其余按序填充。
    """
    lines: list[str] = []
    size = 0

    def add(line: str) -> bool:
        nonlocal size
        cost = len(line) + 1
        if size + cost > budget:
            return False
        lines.append(line)
        size += cost
        return True

    facts = [f for f in ledgers["facts"] if f.fact_type != 1]  # 私有信念走⑧b
    # ① 聚合结论（卷摘要/闭包节点）：信息密度最高，恒入
    for f in facts:
        if f.fact_type == AGGREGATE_FACT_TYPE:
            if not add(f"- {f.fact_key}：{f.content}"):
                return "\n".join(lines)
    # ② 当前章确定性键直查：本章确立的世界事实 + 本章埋设/回收的伏笔
    span = f"第 {chapter_no} 章"
    for f in facts:
        if f.fact_type == 0 and f.belief_status == 0 and f.source_span and f.source_span.startswith(span):
            if not add(f"- 本章确立：{f.fact_key}：{f.content}"):
                return "\n".join(lines)
    for f in ledgers["foreshadows"]:
        if f.planted_chapter == chapter_no:
            if not add(f"- 本章埋设伏笔：{f.name}（{f.content or ''}）"):
                return "\n".join(lines)
        elif f.status == 1 and f.recycled_chapter == chapter_no:
            if not add(f"- 本章回收伏笔：{f.name}（{f.recycled_note or ''}）"):
                return "\n".join(lines)
    # ③ 时间近邻：近 3 章确立的事实
    for back in (1, 2, 3):
        if chapter_no - back <= 0:
            continue
        s = f"第 {chapter_no - back} 章"
        for f in facts:
            if f.fact_type == 0 and f.belief_status == 0 and f.source_span and f.source_span.startswith(s):
                if not add(f"- 近章事实：{f.fact_key}：{f.content}"):
                    return "\n".join(lines)
    # ④ 近 3 章定稿摘要（确定性键：章节摘要）
    recent = [c for c in ledgers["chapters"] if c.status == 1 and c.chapter_no < chapter_no][-3:]
    for c in recent:
        if not add(f"- 第 {c.chapter_no} 章摘要：{c.summary or c.title or ''}"):
            return "\n".join(lines)
    return "\n".join(lines)


def _emotion_clamped(value: Any) -> int | None:
    """情感值归一：round + clamp 到 -5..+5。非数值返回 None。"""
    if value is None:
        return None
    try:
        v = round(float(value))
    except (TypeError, ValueError):
        return None
    return max(-5, min(5, v))


async def _maybe_aggregate_volume(db: AsyncSession, project: NovelProject) -> str | None:
    """M3 层级聚合：每 VOLUME_SIZE 章定稿后生成卷摘要（fact_type=3 聚合节点）。

    在「章节框架」环执行前调用：当前章号为卷末+1 且对应卷摘要缺失时聚合。
    fail-open：任何失败不阻断环节推进。
    """
    ch = project.current_chapter or 0
    if ch < 2 or (ch - 1) % VOLUME_SIZE != 0:
        return None
    volume = (ch - 1) // VOLUME_SIZE
    a, b = (volume - 1) * VOLUME_SIZE + 1, volume * VOLUME_SIZE
    key = f"聚合@卷{volume}"
    existing = (
        await db.execute(
            select(NovelFact).where(NovelFact.project_id == project.id, NovelFact.fact_key == key)
        )
    ).scalar_one_or_none()
    if existing:
        return None
    chapters = (
        await db.execute(
            select(NovelChapter)
            .where(
                NovelChapter.project_id == project.id,
                NovelChapter.status == 1,
                NovelChapter.chapter_no >= a,
                NovelChapter.chapter_no <= b,
            )
            .order_by(NovelChapter.chapter_no)
        )
    ).scalars().all()
    if len(chapters) < VOLUME_SIZE:
        return None
    lines = []
    for c in chapters:
        ev = c.emotion_value if c.emotion_value is not None else "未标"
        lines.append(f"第{c.chapter_no}章《{c.title or ''}》：{c.summary or ''}（情感值 {ev}）")
    cfg = await _resolve_stage_cfg(db, project, "章节框架")
    if cfg is None:
        return None
    prompt = (
        f"你是故事架构师。以下是《{project.name}》第 {a}-{b} 章的章节摘要：\n"
        + "\n".join(lines)
        + f"\n\n请生成卷{volume}（第 {a}-{b} 章）的聚合摘要（300 字内），覆盖："
          "剧情主线推进 / 关键转折 / 主要角色状态变化 / 伏笔埋设与回收 / 遗留冲突。"
          "只输出摘要正文，不要任何标题或前缀。"
    )
    text = await llm_client.chat(
        [{"role": "user", "content": prompt}], cfg=cfg, temperature=0.4, max_tokens=1200, timeout=180.0
    )
    if not text:
        return None
    await _upsert_fact(db, project.id, key, text.strip(), fact_type=AGGREGATE_FACT_TYPE, source_span=f"第 {a}-{b} 章")
    return f"卷{volume}聚合完成（第 {a}-{b} 章）"


async def _closure_check(db: AsyncSession, project: NovelProject, chapter_no: int) -> list[str]:
    """M3 原子闭包：定稿推进前校验台账闭环（纪律⑭）。返回警告列表。"""
    warnings: list[str] = []
    foreshadows = (
        await db.execute(select(NovelForeshadow).where(NovelForeshadow.project_id == project.id))
    ).scalars().all()
    for f in foreshadows:
        if f.status == 0 and f.planted_chapter and chapter_no - f.planted_chapter >= STALE_FORESHADOW_CHAPTERS:
            warnings.append(
                f"开放线索「{f.name}」自第 {f.planted_chapter} 章埋设已过 {chapter_no - f.planted_chapter} 章未回收，请安排回收"
            )
        if f.status == 1 and f.recycled_chapter is not None and f.recycled_chapter < f.planted_chapter:
            warnings.append(
                f"伏笔「{f.name}」回收章（{f.recycled_chapter}）早于埋设章（{f.planted_chapter}），数据异常"
            )
    # 证据接地：本章定稿写回的事实不得为空内容（纪律⑤）
    empty = (
        await db.execute(
            select(NovelFact.fact_key).where(
                NovelFact.project_id == project.id,
                NovelFact.fact_type == 0,
                NovelFact.source_span == f"第 {chapter_no} 章·定稿",
                func.length(func.ifnull(NovelFact.content, "")) == 0,
            )
        )
    ).scalars().all()
    if empty:
        warnings.append(f"本章定稿写回的空内容事实：{', '.join(empty)}")
    return warnings


async def _write_closure_note(db: AsyncSession, project: NovelProject, chapter_no: int, warnings: list[str]) -> None:
    """闭包结果落库：有警告写「闭包@第N章」聚合节点；无警告则清除旧节点。"""
    key = f"闭包@第{chapter_no}章"
    if warnings:
        await _upsert_fact(
            db, project.id, key, json.dumps(warnings, ensure_ascii=False),
            fact_type=AGGREGATE_FACT_TYPE, source_span=f"第 {chapter_no} 章",
        )
    else:
        row = (
            await db.execute(
                select(NovelFact).where(NovelFact.project_id == project.id, NovelFact.fact_key == key)
            )
        ).scalar_one_or_none()
        if row:
            await db.delete(row)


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

    # ⑧ 图谱记忆块：planned reconstruction（M3：token 预算检索，替代静态截断）
    reserved = {"全书规划", "一句话梗概", "故事前提", "核心冲突"}
    world = [f for f in ledgers["facts"] if f.fact_type == 0 and f.belief_status == 0 and f.fact_key not in reserved]
    if world:
        memory = _planned_reconstruction(ledgers, chapter_no)
        if memory:
            lines.append(f"## ⑧ 图谱记忆块（planned reconstruction，预算 {MEMORY_BUDGET} 字）")
            lines.append(memory)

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
    if stage == "初稿":
        ch = next((c for c in ledgers["chapters"] if c.chapter_no == chapter_no), None)
        if ch and ch.review_note:
            rv = ch.review_note or {}
            issues = rv.get("issues") or []
            if rv.get("verdict") == "返修" and issues:
                task += (
                    f"\n\n## 上轮审查问题清单（返修重写：必须逐条解决，解决不了的用伏笔/修正补丁承接）\n"
                    f"{json.dumps(issues, ensure_ascii=False)}"
                )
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
    """JSON 环执行：调 LLM → 校验产出；纪律⑱ 空产出降思考档重试一次。

    M4：模型族归一（_resolve_stage_cfg：按环节/锁定/异模型）+ 熔断（纪律⑰：
    ModelCallError → _breaker_fail 计数，成功 → _breaker_reset；连续失败 ≥3 阻断）。
    """
    params = STAGE_PARAMS[stage]
    blocked = _breaker_check(project.id)
    if blocked:
        return {"ok": False, "error": blocked}
    cfg = await _resolve_stage_cfg(db, project, stage)
    if cfg is None:
        if stage == "审查" and project.review_model:
            return {
                "ok": False,
                "error": (
                    f"审查模型「{project.review_model}」无可用接入配置"
                    "（纪律⑰：不静默换模型，请检查 admin → 模型管理）"
                ),
            }
        if project.main_model:
            return {
                "ok": False,
                "error": (
                    f"主模型「{project.main_model}」无可用接入配置"
                    "（纪律⑰：不静默换模型，请检查 admin → 模型管理）"
                ),
            }
        return {"ok": False, "error": "未配置可用对话模型（llm_provider）"}
    last_err: str | None = None
    for attempt in range(2):
        temp = params["temperature"] if attempt == 0 else max(0.0, params["temperature"] - 0.2)
        eff = params["effort"] if attempt == 0 else None  # M4：原始档（高/中/轻/关），按模型族归一在 llm_client 内
        messages = _stage_messages(stage, board, chapter_no, ledgers, instruction)
        try:
            data = await llm_client.chat_json(
                messages, cfg=cfg, temperature=temp,
                max_tokens=params["max_tokens"], timeout=600.0, reasoning_effort=eff,
                strict=True,
            )
        except llm_client.ModelCallError as exc:
            _breaker_fail(project.id)
            last_err = f"模型调用失败（{exc}）"
            continue
        if data is None:
            last_err = "模型未返回有效 JSON"
            continue
        ok, err, model = validate_stage_output(stage, data)
        if ok:
            _breaker_reset(project.id)
            return {"ok": True, "model": model}
        last_err = err
    return {"ok": False, "error": f"{stage} 产出未通过校验（已降档重试一次）：{last_err}"}


async def _extract_ledgers(
    db: AsyncSession, project: NovelProject, chapter_no: int, content: str
) -> Any | None:
    """M4 台账抽取（纪律⑫ 两段式握手）：定稿后走独立 0.1/关 低随机通道，只抽不改。

    失败策略 fail-open：正文照常定稿，写 fact「抽取失败@第N章」(fact_type=3) 留痕；
    ModelCallError 计入熔断（纪律⑰），业务校验失败不计数。
    """
    params = EXTRACT_PARAMS
    blocked = _breaker_check(project.id)
    if blocked:
        await _upsert_fact(
            db, project.id, f"抽取失败@第{chapter_no}章", blocked, fact_type=AGGREGATE_FACT_TYPE
        )
        return None
    cfg = await _resolve_stage_cfg(db, project, "定稿")
    if cfg is None:
        await _upsert_fact(
            db, project.id, f"抽取失败@第{chapter_no}章",
            "模型接入不可用（纪律⑰：不静默换模型）", fact_type=AGGREGATE_FACT_TYPE,
        )
        return None
    ledgers = await _load_ledgers(db, project.id)
    keys = [f.fact_key for f in ledgers["facts"] if f.fact_type != AGGREGATE_FACT_TYPE]
    open_fs = [f.name for f in ledgers["foreshadows"] if f.status == 0]
    names = [c.name for c in ledgers["characters"]]
    context = (
        "## 已有确定性键（新事实必须复用同名键，禁止同义新键）\n"
        + ("、".join(keys) if keys else "(空)")
        + "\n## 开放伏笔（可回收候选）\n"
        + ("、".join(open_fs) if open_fs else "(无)")
        + "\n## 人物清单\n"
        + ("、".join(names) if names else "(无)")
    )
    messages = [
        {"role": "system", "content": EXTRACT_RULE_CARD},
        {"role": "user", "content": f"{context}\n\n## 第 {chapter_no} 章定稿正文\n{content}"},
    ]
    try:
        data = await llm_client.chat_json(
            messages, cfg=cfg, temperature=params["temperature"],
            max_tokens=params["max_tokens"], timeout=300.0,
            reasoning_effort=params["effort"], strict=True,
        )
    except llm_client.ModelCallError as exc:
        _breaker_fail(project.id)
        await _upsert_fact(
            db, project.id, f"抽取失败@第{chapter_no}章",
            f"模型调用失败：{exc}", fact_type=AGGREGATE_FACT_TYPE,
        )
        return None
    if data is None:
        await _upsert_fact(
            db, project.id, f"抽取失败@第{chapter_no}章", "模型未返回有效 JSON", fact_type=AGGREGATE_FACT_TYPE
        )
        return None
    ok, err, model = validate_extract_output(data)
    if not ok:
        await _upsert_fact(
            db, project.id, f"抽取失败@第{chapter_no}章", err or "校验失败", fact_type=AGGREGATE_FACT_TYPE
        )
        return None
    return model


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
        ch.tokens = len(model.content)
        ch.emotion_value = _emotion_clamped(model.emotion_value)
        # M4 两段式握手（纪律⑫）：台账增量走独立 0.1/关 抽取通道，不再由定稿正文混产
        extract = await _extract_ledgers(db, project, chapter_no, model.content)
        if extract is None:
            ch.summary = "(台账抽取失败，见台账「抽取失败」节点)"
            return f"第 {chapter_no} 章定稿完成（{len(model.content)} 字）｜台账抽取失败，已降级留痕"
        ch.summary = extract.chapter_summary
        if extract.emotion_value is not None:
            ch.emotion_value = _emotion_clamped(extract.emotion_value)
        span = f"第 {chapter_no} 章·定稿"
        for f in extract.new_facts:
            await _upsert_fact(
                db, project.id, f.get("fact_key", ""), f.get("content", ""),
                fact_type=_parse_fact_type(f.get("fact_type")), source_span=span,
            )
        for f in extract.new_foreshadows:
            await _upsert_foreshadow(
                db, project.id, f.get("name", ""), f.get("content"),
                _as_int(f.get("planted_chapter"), chapter_no),
            )
        for f in extract.recycled_foreshadows:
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
        for bc in extract.belief_changes:
            char_id = await _resolve_character_id(db, project.id, bc.character) if bc.character else None
            key = _belief_fact_key(bc.fact_key, bc.character)
            await _upsert_fact(
                db, project.id, key, bc.content,
                fact_type=1, source_character_id=char_id, source_span=span, belief_status=0,
            )
        return (
            f"第 {chapter_no} 章定稿完成（{len(model.content)} 字）｜"
            f"写回台账：新事实 {len(extract.new_facts)} 条、新伏笔 {len(extract.new_foreshadows)} 条、"
            f"回收伏笔 {len(extract.recycled_foreshadows)} 条、信念变化 {len(extract.belief_changes)} 条"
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
    blocked = _breaker_check(project.id)
    if blocked:
        return {"ok": False, "error": blocked}
    async with _project_lock(project.id):
        # M3 层级聚合：卷末+1 章时先补卷摘要（fail-open），供必看板⑧检索
        if stage == "章节框架":
            await _maybe_aggregate_volume(db, project)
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
        blocked = _breaker_check(project.id)
        if blocked:
            yield {"type": "error", "content": blocked}
            return
        params = STAGE_PARAMS[stage]
        # M4：模型族归一 + 主模型按书锁定（纪律⑬/⑰）
        cfg = await _resolve_stage_cfg(db, project, stage)
        if cfg is None:
            yield {
                "type": "error",
                "content": (
                    f"主模型「{project.main_model}」无可用接入配置"
                    "（纪律⑰：不静默换模型，请检查 admin → 模型管理）"
                ),
            }
            return
        ledgers = await _load_ledgers(db, project.id)
        board = _build_board(project, ledgers, stage, project.current_chapter, instruction)
        chapter_no = project.current_chapter

        for attempt in range(2):
            temp = params["temperature"] if attempt == 0 else max(0.0, params["temperature"] - 0.2)
            eff = params["effort"] if attempt == 0 else None  # M4：原始档，llm_client 内按模型族归一
            messages = _stage_messages(stage, board, chapter_no, ledgers, instruction)
            chunks: list[str] = []
            try:
                async for piece in llm_client.chat_stream(
                    messages, cfg=cfg, temperature=temp,
                    max_tokens=params["max_tokens"], timeout=600.0, reasoning_effort=eff,
                    strict=True,
                ):
                    chunks.append(piece)
                    if attempt == 0:
                        yield {"type": "delta", "content": piece}
            except llm_client.ModelCallError as exc:
                _breaker_fail(project.id)
                if attempt == 1:
                    yield {"type": "error", "content": f"初稿模型调用失败（{exc}），已计入熔断（纪律⑰）"}
                    return
                continue
            text = "".join(chunks)
            ok, err = validate_draft_text(text)
            if ok:
                _breaker_reset(project.id)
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
    closure_warnings: list[str] = []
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
        elif row is not None and row.revision_count >= MAX_REVISIONS:
            # M3 打回重写上限：返修超过 MAX_REVISIONS 次不再循环，强制通过并留档
            nxt, nch = "定稿", ch
            await _upsert_fact(
                db, project.id, f"返修记录@第{ch}章",
                f"审查「返修」达 {MAX_REVISIONS} 次上限，程序强制通过进入定稿（纪律⑯：不无限返修）",
                fact_type=AGGREGATE_FACT_TYPE, source_span=f"第 {ch} 章",
            )
        else:
            if row is not None:
                row.revision_count = (row.revision_count or 0) + 1
            nxt, nch = "初稿", ch  # 审查不通过 → 返修重写
    elif stage == "定稿":
        plan = await _get_plan(db, project.id)
        total = len(plan.get("chapters", [])) if plan else 0
        if total and ch >= total:
            nxt, nch = FINISH_STAGE, ch
            project.status = 0
        else:
            nxt, nch = "章节框架", ch + 1
        # M3 原子闭包：定稿推进前校验台账闭环（纪律⑭）
        closure_warnings = await _closure_check(db, project, ch)
        await _write_closure_note(db, project, ch, closure_warnings)
    elif stage == FINISH_STAGE:
        return {"ok": True, "stage": stage, "chapter": ch, "finished": True}
    else:
        nxt, nch = _next_pointers(project)
    project.current_stage = nxt
    project.current_chapter = nch
    return {
        "ok": True,
        "stage": nxt,
        "chapter": nch,
        "finished": nxt == FINISH_STAGE,
        "closure_warnings": closure_warnings,
    }


async def reject(db: AsyncSession, project: NovelProject, reason: str) -> dict[str, Any]:
    """用户打回：按原因路由到目标环起点（指针回退）。"""
    target = _route_reject(reason)
    project.current_stage = target
    return {"ok": True, "stage": target, "chapter": project.current_chapter, "reason": reason}
