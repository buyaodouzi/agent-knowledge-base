"""test_novel_writer.py —— 状态机/装配层/校验纯函数测试（无需 DB）。"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.models import NovelChapter, NovelFact, NovelForeshadow, NovelProject
from app.schemas.novel_stage import validate_draft_text, validate_stage_output
from app.services import novel_writer
from app.services.novel_writer import (
    STAGE_ORDER,
    STAGE_PARAMS,
    _advance_guard,
    _as_int,
    _build_board,
    _next_pointers,
    _parse_fact_type,
    _route_reject,
    _stage_messages,
)


def _project(stage: str, chapter: int = 0) -> NovelProject:
    return NovelProject(name="测试书", genre="武侠", current_stage=stage, current_chapter=chapter)


# ---------- 状态机指针（纪律⑨：程序裁决） ----------

def test_next_pointers_opening_sequence():
    assert _next_pointers(_project("构思")) == ("深化构思", 0)
    assert _next_pointers(_project("深化构思")) == ("人物种子", 0)
    assert _next_pointers(_project("人物种子")) == ("全书规划", 0)
    assert _next_pointers(_project("全书规划")) == ("章节框架", 1)


def test_next_pointers_chapter_cycle():
    assert _next_pointers(_project("章节框架", 1)) == ("初稿", 1)
    assert _next_pointers(_project("初稿", 1)) == ("审查", 1)
    assert _next_pointers(_project("定稿", 1)) == ("章节框架", 2)
    assert _next_pointers(_project("定稿", 7)) == ("章节框架", 8)


def test_route_reject_keywords():
    assert _route_reject("人物性格不对") == "人物种子"
    assert _route_reject("大纲矛盾") == "全书规划"
    assert _route_reject("本章框架不合理") == "章节框架"
    assert _route_reject("文风不对") == "深化构思"
    assert _route_reject("不好看") == "初稿"


# ---------- 产出校验（纪律⑩：缺字段不启动） ----------

def test_validate_stage_output_concept():
    ok, err, model = validate_stage_output("构思", {"theme": "复仇", "logline": "x", "premise": "y", "conflict": "z"})
    assert ok and err is None and model.theme == "复仇"
    ok2, err2, _ = validate_stage_output("构思", {"theme": "复仇"})
    assert not ok2 and "logline" in err2


def test_validate_stage_output_characters_relations_ok():
    payload = {
        "characters": [
            {"name": "甲", "role": "主角", "goal": "g", "obstacle": "o", "arc": "a",
             "relations": {"乙": "宿敌（仇敌）：灭门之仇"}},
            {"name": "乙", "role": "反派", "goal": "g", "obstacle": "o", "arc": "a"},
            {"name": "丙", "role": "配角", "goal": "g", "obstacle": "o", "arc": "a"},
        ]
    }
    ok, err, model = validate_stage_output("人物种子", payload)
    assert ok and err is None and len(model.characters) == 3


def test_validate_stage_output_plan_foreshadow():
    payload = {
        "main_line": "主线", "sub_lines": [],
        "chapters": [{"title": "第一章", "hook": "看点"}],
        "foreshadows": [{"name": "血玉", "content": "隐情", "planted_chapter": 1, "recycle_plan": "第10章回收"}],
    }
    ok, err, model = validate_stage_output("全书规划", payload)
    assert ok and err is None and len(model.chapters) == 1


def test_validate_stage_output_review_verdict():
    ok, _, model = validate_stage_output(
        "审查", {"verdict": "返修", "issues": [{"problem": "节奏拖", "position": "开头", "severity": "中", "suggestion": "删铺垫"}]}
    )
    assert ok and model.verdict == "返修"


def test_validate_draft_text():
    ok, _ = validate_draft_text("甲" * 600)
    assert ok
    ok2, err2 = validate_draft_text("太短")
    assert not ok2 and err2


# ---------- 装配层（必看板 + 消息） ----------

def test_build_board_injects_ledgers():
    facts = [NovelFact(project_id=1, fact_key="一句话梗概", content="少年复仇")]
    chapters = [NovelChapter(project_id=1, chapter_no=1, status=1, content="甲" * 250)]
    foreshadows = [NovelForeshadow(project_id=1, name="血玉", content="隐情", planted_chapter=1, status=0)]
    ledgers = {"characters": [], "facts": facts, "foreshadows": foreshadows, "chapters": chapters}
    board = _build_board(_project("初稿", 2), ledgers, "初稿", 2)
    assert "少年复仇" in board
    assert "血玉" in board
    assert "上一章（第 1 章）结尾语感锚" in board
    assert "规则切片" not in board  # 规则卡在 _stage_messages 里拼


def test_stage_messages_review_attaches_draft():
    ledgers = {"characters": [], "facts": [], "foreshadows": [],
               "chapters": [NovelChapter(project_id=1, chapter_no=1, status=0, content="正文内容")]}
    messages = _stage_messages("审查", "board", 1, ledgers)
    assert messages[0]["role"] == "system" and "规则切片" in messages[0]["content"]
    assert "待审查初稿全文" in messages[1]["content"] and "正文内容" in messages[1]["content"]


def test_stage_params_cover_all_stages():
    assert list(STAGE_PARAMS) == STAGE_ORDER


# ---------- 容错解析 + 推进守卫（纪律⑩ / 返修解锁 force） ----------

def test_as_int_and_fact_type_tolerant():
    assert _as_int("3") == 3
    assert _as_int("", 7) == 7
    assert _as_int(None, 1) == 1
    assert _parse_fact_type(1) == 1
    assert _parse_fact_type("2") == 2
    assert _parse_fact_type("时间线设定") == 0  # 字符串标签容错 → 世界事实
    assert _parse_fact_type("角色私有信念") == 1
    assert _parse_fact_type("假设分支") == 2
    assert _parse_fact_type(None) == 0


def test_advance_guard_concept_missing():
    p = _project("构思")
    p.theme = None
    assert asyncio.run(_advance_guard(None, p)) == "构思产物（主题）"


def test_advance_guard_style_anchor_ok():
    p = _project("深化构思")
    p.style_anchor = "冷峻"
    assert asyncio.run(_advance_guard(None, p)) == ""


def test_advance_rejects_without_draft(monkeypatch):
    async def _none_chapter(db, pid, no):
        return None

    monkeypatch.setattr(novel_writer, "_get_chapter", _none_chapter)
    result = asyncio.run(novel_writer.advance(None, _project("初稿", 1)))
    assert result["ok"] is False and "第 1 章初稿正文" in result["error"]


def test_advance_force_passes_review(monkeypatch):
    row = NovelChapter(project_id=1, chapter_no=1)
    row.review_note = {"verdict": "返修", "issues": []}

    async def _fake_chapter(db, pid, no):
        return row

    monkeypatch.setattr(novel_writer, "_get_chapter", _fake_chapter)
    result = asyncio.run(novel_writer.advance(None, _project("审查", 1), force=True))
    assert result["ok"] is True and result["stage"] == "定稿"


# ---------- M2 信念归属 ----------

def test_belief_fact_key_normalization():
    assert novel_writer._belief_fact_key("父亲之死真相", "林昭") == "父亲之死真相@林昭"
    assert novel_writer._belief_fact_key("父亲之死真相@林昭", "林昭") == "父亲之死真相@林昭"
    assert novel_writer._belief_fact_key("父亲之死真相", None) == "父亲之死真相"
    assert novel_writer._belief_fact_key("", "林昭") == ""


def test_finalize_belief_change_schema():
    from app.schemas.novel_stage import BeliefChange, FinalizeOutput

    bc = BeliefChange.model_validate(
        {"fact_key": "父亲之死真相", "content": "相信山贼所杀", "character": "林昭"}
    )
    assert bc.character == "林昭"
    out = FinalizeOutput.model_validate(
        {
            "content": "正文" * 300,
            "chapter_summary": "一句话",
            "belief_changes": [{"fact_key": "k", "content": "v", "character": "某人"}],
        }
    )
    assert out.belief_changes[0].fact_key == "k"


# ---------- M3：planned reconstruction / 层级聚合 / 打回重写 ----------

def _fact(key: str, content: str, fact_type: int = 0, span: str | None = None,
          belief_status: int = 0) -> NovelFact:
    return NovelFact(
        project_id=1, fact_key=key, content=content, fact_type=fact_type,
        source_span=span, belief_status=belief_status,
    )


def test_planned_reconstruction_priority_and_budget():
    ledgers = {
        "characters": [], "foreshadows": [], "chapters": [],
        "facts": [
            _fact("聚合@卷1", "卷1摘要" * 20, fact_type=3),
            _fact("全书规划", "规划", fact_type=0),
            _fact("本章事实A", "甲", fact_type=0, span="第 3 章·定稿"),
            _fact("近章事实B", "乙", fact_type=0, span="第 2 章·定稿"),
            _fact("早期事实C", "丙", fact_type=0, span="第 1 章·定稿"),
        ],
    }
    text = novel_writer._planned_reconstruction(ledgers, 3)
    # 聚合恒入、本章确立在近章之前、近章事实按时间倒序
    assert "聚合@卷1" in text
    assert "本章确立：本章事实A" in text
    assert "近章事实：近章事实B" in text
    assert text.index("本章确立") < text.index("近章事实")
    # 预算耗尽即止：仅容纳聚合行的预算下，后续条目被截断
    agg_line_len = len("- 聚合@卷1：" + "卷1摘要" * 20) + 1
    tiny = novel_writer._planned_reconstruction(ledgers, 3, budget=agg_line_len + 10)
    assert "聚合@卷1" in tiny
    assert "本章事实A" not in tiny


def test_planned_reconstruction_chapter_foreshadows():
    ledgers = {
        "characters": [], "facts": [],
        "foreshadows": [
            NovelForeshadow(project_id=1, name="埋", content="v", planted_chapter=3, status=0),
            NovelForeshadow(project_id=1, name="收", content="v", planted_chapter=1, status=1, recycled_chapter=3),
        ],
        "chapters": [],
    }
    text = novel_writer._planned_reconstruction(ledgers, 3)
    assert "本章埋设伏笔：埋" in text
    assert "本章回收伏笔：收" in text


def test_emotion_clamped():
    assert novel_writer._emotion_clamped(None) is None
    assert novel_writer._emotion_clamped("x") is None
    assert novel_writer._emotion_clamped(3.4) == 3
    assert novel_writer._emotion_clamped(-7) == -5
    assert novel_writer._emotion_clamped(8) == 5


def test_board_includes_planned_reconstruction_section():
    ledgers = {
        "characters": [],
        "facts": [_fact("世界事实X", "内容", fact_type=0, span="第 2 章·定稿")],
        "foreshadows": [],
        "chapters": [],
    }
    board = _build_board(_project("初稿", 2), ledgers, "初稿", 2)
    assert "⑧ 图谱记忆块（planned reconstruction" in board


def test_stage_messages_draft_injects_revision_issues():
    ch = NovelChapter(project_id=1, chapter_no=1, status=0)
    ch.review_note = {
        "verdict": "返修",
        "issues": [{"problem": "节奏拖沓", "position": "开头", "severity": "中", "suggestion": "删铺垫"}],
    }
    ledgers = {"characters": [], "facts": [], "foreshadows": [], "chapters": [ch]}
    messages = _stage_messages("初稿", "board", 1, ledgers)
    assert "上轮审查问题清单" in messages[1]["content"]
    assert "节奏拖沓" in messages[1]["content"]
    # 通过结论不注入返修清单
    ch.review_note = {"verdict": "通过", "issues": []}
    messages = _stage_messages("初稿", "board", 1, ledgers)
    assert "上轮审查问题清单" not in messages[1]["content"]


def test_advance_revision_increments(monkeypatch):
    row = NovelChapter(project_id=1, chapter_no=1)
    row.revision_count = 0
    row.review_note = {"verdict": "返修", "issues": []}

    async def _fake_chapter(db, pid, no):
        return row

    monkeypatch.setattr(novel_writer, "_get_chapter", _fake_chapter)
    result = asyncio.run(novel_writer.advance(None, _project("审查", 1)))
    assert result["ok"] is True and result["stage"] == "初稿"
    assert row.revision_count == 1


def test_advance_revision_cap_force_pass(monkeypatch):
    row = NovelChapter(project_id=1, chapter_no=1)
    row.revision_count = novel_writer.MAX_REVISIONS
    row.review_note = {"verdict": "返修", "issues": []}
    recorded: list[tuple] = []

    async def _fake_chapter(db, pid, no):
        return row

    async def _fake_upsert(db, pid, key, content, **kw):
        recorded.append((key, kw.get("fact_type")))

    monkeypatch.setattr(novel_writer, "_get_chapter", _fake_chapter)
    monkeypatch.setattr(novel_writer, "_upsert_fact", _fake_upsert)
    result = asyncio.run(novel_writer.advance(None, _project("审查", 1)))
    assert result["ok"] is True and result["stage"] == "定稿"
    assert recorded and recorded[0] == (f"返修记录@第1章", novel_writer.AGGREGATE_FACT_TYPE)
