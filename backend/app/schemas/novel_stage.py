"""app/schemas/novel_stage.py —— 8 环节产出的正式 schema（评审缺口 G6）。

每个环节的 JSON 产出由 Pydantic 模型校验：缺字段/字段不合法 = 打回本环（纪律⑩）。
初稿是纯文本正文，不走 JSON schema，单独做字数校验（validate_draft_text）。
定稿 = 修订正文 + 台账增量清单（唯一写回者 A7 的输出契约）。
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, model_validator

MIN_STYLE_ANCHOR_CHARS = 300
MIN_DRAFT_CHARS = 500  # POC 短篇档阈值；长篇档按篇幅档调大


class ConceptOutput(BaseModel):
    """构思：theme/logline/premise/conflict 四字段必填。"""

    theme: str
    logline: str
    premise: str
    conflict: str


class DeepenOutput(BaseModel):
    """深化构思：文风锚点 ≥300 字。"""

    style_anchor: str = Field(min_length=MIN_STYLE_ANCHOR_CHARS)


class CharacterSeed(BaseModel):
    """人物种子：单个核心人物的产出契约（关系必须是确定性关系行）。"""

    name: str
    role: str = "配角"
    goal: str
    obstacle: str
    arc: str
    personality: str | None = None
    relations: dict[str, str] | None = None
    belief_note: str | None = None


class CharactersOutput(BaseModel):
    """人物种子：≥3 个核心人物。"""

    characters: list[CharacterSeed] = Field(min_length=3)

    @model_validator(mode="before")
    @classmethod
    def _normalize_characters(cls, data: Any) -> Any:
        """容错：模型偶发把 characters 输出成按名字键的字典，转成标准数组。"""
        if isinstance(data, dict) and isinstance(data.get("characters"), dict):
            data = dict(data)
            data["characters"] = [
                {"name": str(k), **(v if isinstance(v, dict) else {})}
                for k, v in data["characters"].items()
            ]
        return data


class PlanChapter(BaseModel):
    title: str
    hook: str  # 一句话看点


class PlanForeshadow(BaseModel):
    name: str
    content: str
    planted_chapter: int
    recycle_plan: str


class PlanOutput(BaseModel):
    """全书规划：章节目录 + 每章看点 + 伏笔清单 + 主线/支线。"""

    main_line: str
    sub_lines: list[str] = []
    chapters: list[PlanChapter] = Field(min_length=1)
    foreshadows: list[PlanForeshadow] = []


class OutlineOutput(BaseModel):
    """章节框架：看点/戏眼/四元组（目标-冲突-转折-悬念）四字段必填；偏离大纲须显式标注。"""

    title: str
    hook: str  # 本章看点
    climax: str  # 戏眼
    goal: str  # 四元组-目标
    conflict: str  # 四元组-冲突
    turn: str  # 四元组-转折
    suspense: str  # 四元组-悬念
    foreshadow_plan: str | None = None
    deviation_note: str | None = None


class ReviewIssue(BaseModel):
    problem: str
    position: str
    severity: Literal["高", "中", "低"]
    suggestion: str


class ReviewOutput(BaseModel):
    """审查：逐条问题清单 + 结论；只提问题不改稿（纪律⑮）。"""

    verdict: Literal["通过", "返修"] = "通过"
    issues: list[ReviewIssue] = Field(min_length=1)


class BeliefChange(BaseModel):
    """信念变化条目：fact_key 为确定性键；character 为持有该信念的角色名（可空）。"""

    fact_key: str
    content: str
    character: str | None = None


class FinalizeOutput(BaseModel):
    """定稿：修订正文 + 情感值（M4 起台账增量移入独立抽取通道 FinalizeExtractOutput）。

    纪律⑫ 两段式握手：正文生成与台账抽取分离——正文按定稿参数（0.4/轻），
    抽取按 0.1/关 低随机通道（_extract_ledgers），互不污染。
    """

    content: str = Field(min_length=MIN_DRAFT_CHARS)
    emotion_value: float | None = None  # 章末情感值（M3 情感弧线用，可空）


class FinalizeExtractOutput(BaseModel):
    """定稿台账抽取（0.1/关 低随机通道）：只抽不改，产出四本台账增量。

    new_facts 元素：{fact_key, content, fact_type, source_character_id|None, source_span, belief_status}
    new_foreshadows 元素：{name, content, planted_chapter}
    recycled_foreshadows 元素：{name, recycled_note}
    belief_changes 元素：{fact_key, content, character|None}——按角色归属写入私有信念视图（M2）
    """

    chapter_summary: str = Field(min_length=2)
    new_facts: list[dict] = []
    new_foreshadows: list[dict] = []
    recycled_foreshadows: list[dict] = []
    belief_changes: list[BeliefChange] = []
    emotion_value: float | None = None


STAGE_SCHEMAS: dict[str, type[BaseModel]] = {
    "构思": ConceptOutput,
    "深化构思": DeepenOutput,
    "人物种子": CharactersOutput,
    "全书规划": PlanOutput,
    "章节框架": OutlineOutput,
    "审查": ReviewOutput,
    "定稿": FinalizeOutput,
}


def validate_stage_output(stage: str, payload: Any) -> tuple[bool, str | None, BaseModel | None]:
    """校验环节 JSON 产出。

    返回 (是否通过, 失败原因, 解析后的模型)。失败原因可读、可直接回给用户。
    纪律⑩：缺字段不启动下一环——校验失败由状态机打回本环，指针不动。
    """
    schema = STAGE_SCHEMAS.get(stage)
    if schema is None:
        return False, f"未知环节：{stage}", None
    if not isinstance(payload, dict):
        return False, f"{stage} 产出必须是 JSON 对象", None
    try:
        model = schema.model_validate(payload)
    except ValidationError as exc:
        details = "；".join(
            f"{'.'.join(str(x) for x in e['loc'])}：{e['msg']}" for e in exc.errors()[:5]
        )
        return False, f"{stage} 产出校验失败——{details}", None
    return True, None, model


def validate_draft_text(text: Any) -> tuple[bool, str | None]:
    """校验初稿/定稿正文：非空且字数达标（纪律⑱ 空产出不落库）。"""
    if not isinstance(text, str) or not text.strip():
        return False, "正文为空，按纪律⑱不落库"
    if len(text.strip()) < MIN_DRAFT_CHARS:
        return False, f"正文字数不足（{len(text.strip())} < {MIN_DRAFT_CHARS} 字）"
    return True, None


def validate_extract_output(payload: Any) -> tuple[bool, str | None, FinalizeExtractOutput | None]:
    """校验定稿台账抽取产出（M4：独立 0.1/关 通道，纪律⑫ 两段式握手）。"""
    if not isinstance(payload, dict):
        return False, "台账抽取产出必须是 JSON 对象", None
    try:
        model = FinalizeExtractOutput.model_validate(payload)
    except ValidationError as exc:
        details = "；".join(
            f"{'.'.join(str(x) for x in e['loc'])}：{e['msg']}" for e in exc.errors()[:5]
        )
        return False, f"台账抽取校验失败——{details}", None
    return True, None, model
