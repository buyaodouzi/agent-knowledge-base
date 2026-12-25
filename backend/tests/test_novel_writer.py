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
    from app.schemas.novel_stage import BeliefChange, FinalizeExtractOutput, FinalizeOutput

    bc = BeliefChange.model_validate(
        {"fact_key": "父亲之死真相", "content": "相信山贼所杀", "character": "林昭"}
    )
    assert bc.character == "林昭"
    out = FinalizeOutput.model_validate(
        {"content": "正文" * 300, "emotion_value": 1}
    )
    assert out.emotion_value == 1
    # M4：belief_changes/chapter_summary 移入独立抽取通道 schema
    extract = FinalizeExtractOutput.model_validate(
        {
            "chapter_summary": "一句话",
            "belief_changes": [{"fact_key": "k", "content": "v", "character": "某人"}],
        }
    )
    assert extract.belief_changes[0].fact_key == "k"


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


# ---------- M4 模型适配层：熔断（纪律⑰） ----------

def test_extract_params_low_random_channel():
    assert novel_writer.EXTRACT_PARAMS["temperature"] == 0.1
    assert novel_writer.EXTRACT_PARAMS["effort"] == "关"
    assert novel_writer.EXTRACT_PARAMS["max_tokens"] == 4096


def test_breaker_trip_and_window_heal():
    novel_writer._failure_states.clear()
    pid = 999
    for _ in range(novel_writer.MAX_CONSECUTIVE_FAILURES):
        novel_writer._breaker_fail(pid)
    blocked = novel_writer._breaker_check(pid)
    assert blocked and "熔断" in blocked and "纪律" in blocked
    assert novel_writer._breaker_check(pid)  # 窗口内仍阻断
    # 窗口到期 → 半开自愈并复位
    state = novel_writer._failure_states[pid]
    novel_writer._failure_states[pid] = (state[0], state[1] - novel_writer.BREAKER_WINDOW - 1.0)
    assert novel_writer._breaker_check(pid) is None
    assert pid not in novel_writer._failure_states
    novel_writer._failure_states.clear()


def test_breaker_below_threshold_and_reset():
    novel_writer._failure_states.clear()
    pid = 998
    novel_writer._breaker_fail(pid)
    novel_writer._breaker_fail(pid)
    assert novel_writer._breaker_check(pid) is None  # 2 次未达阈值
    novel_writer._breaker_reset(pid)
    assert novel_writer._breaker_check(pid) is None
    novel_writer._failure_states.clear()


def test_resolve_stage_cfg_locked_main_model(monkeypatch):
    calls: list[dict] = []

    async def _fake_resolve(db, **kw):
        calls.append(kw)
        return {"model": "qwen3:32b"}

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    p = _project("初稿", 1)
    p.main_model = "qwen3:32b"
    cfg = asyncio.run(novel_writer._resolve_stage_cfg(None, p, "初稿"))
    assert cfg == {"model": "qwen3:32b"}
    assert calls[-1] == {"model": "qwen3:32b", "no_env_fallback": True, "exact_only": True}


def test_resolve_stage_cfg_review_heterogeneous_model(monkeypatch):
    calls: list[dict] = []

    async def _fake_resolve(db, **kw):
        calls.append(kw)
        return {"model": kw.get("model")}

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    p = _project("审查", 1)
    p.main_model = "qwen3:32b"
    p.review_model = "deepseek-chat"
    cfg = asyncio.run(novel_writer._resolve_stage_cfg(None, p, "审查"))
    assert cfg == {"model": "deepseek-chat"}
    assert calls[-1] == {"model": "deepseek-chat", "no_env_fallback": True, "exact_only": True}


def test_resolve_stage_cfg_review_falls_back_to_main_model(monkeypatch):
    calls: list[dict] = []

    async def _fake_resolve(db, **kw):
        calls.append(kw)
        return {"model": kw.get("model")}

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    p = _project("审查", 1)
    p.main_model = "qwen3:32b"
    cfg = asyncio.run(novel_writer._resolve_stage_cfg(None, p, "审查"))
    assert cfg == {"model": "qwen3:32b"}
    assert calls[-1] == {"model": "qwen3:32b", "no_env_fallback": True, "exact_only": True}


def test_run_json_stage_breaker_blocks_before_model_call(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("构思", 0)
    p.id = 997
    for _ in range(novel_writer.MAX_CONSECUTIVE_FAILURES):
        novel_writer._breaker_fail(p.id)
    ledgers = {"characters": [], "facts": [], "foreshadows": [], "chapters": []}
    result = asyncio.run(novel_writer._run_json_stage(None, p, "构思", "board", 0, ledgers))
    assert result["ok"] is False and "熔断" in result["error"]
    novel_writer._failure_states.clear()


def test_run_json_stage_model_error_counts_breaker(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("构思", 0)
    p.id = 996
    p.main_model = "qwen3:32b"

    async def _fake_resolve(db, **kw):
        return {"model": "qwen3:32b", "provider": "ollama"}

    async def _fake_chat_json(messages, cfg=None, **kw):
        raise novel_writer.llm_client.ModelCallError("boom")

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    monkeypatch.setattr(novel_writer.llm_client, "chat_json", _fake_chat_json)
    ledgers = {"characters": [], "facts": [], "foreshadows": [], "chapters": []}
    result = asyncio.run(novel_writer._run_json_stage(None, p, "构思", "board", 0, ledgers))
    assert result["ok"] is False and "模型调用失败" in result["error"]
    assert novel_writer._failure_states[p.id][0] == 2  # 两次尝试均失败，各计一次
    novel_writer._failure_states.clear()


def test_run_json_stage_success_resets_breaker(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("构思", 0)
    p.id = 995
    p.main_model = "qwen3:32b"
    novel_writer._breaker_fail(p.id)

    async def _fake_resolve(db, **kw):
        return {"model": "qwen3:32b", "provider": "ollama"}

    async def _fake_chat_json(messages, cfg=None, **kw):
        return {"theme": "复仇", "logline": "x", "premise": "y", "conflict": "z"}

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    monkeypatch.setattr(novel_writer.llm_client, "chat_json", _fake_chat_json)
    ledgers = {"characters": [], "facts": [], "foreshadows": [], "chapters": []}
    result = asyncio.run(novel_writer._run_json_stage(None, p, "构思", "board", 0, ledgers))
    assert result["ok"] is True
    assert novel_writer._breaker_check(p.id) is None  # 成功复位
    novel_writer._failure_states.clear()


def test_run_json_stage_locked_model_missing_errors(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("构思", 0)
    p.id = 994
    p.main_model = "ghost-model"

    async def _fake_resolve(db, **kw):
        return None

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    ledgers = {"characters": [], "facts": [], "foreshadows": [], "chapters": []}
    result = asyncio.run(novel_writer._run_json_stage(None, p, "构思", "board", 0, ledgers))
    assert result["ok"] is False and "ghost-model" in result["error"] and "纪律" in result["error"]


# ---------- M4 台账抽取通道（纪律⑫ 两段式握手） ----------

def test_extract_ledgers_success_low_random(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("定稿", 1)
    p.id = 993
    p.main_model = "qwen3:32b"
    seen: dict = {}

    async def _fake_resolve(db, **kw):
        return {"model": "qwen3:32b", "provider": "ollama"}

    async def _fake_ledgers(db, pid):
        return {"characters": [], "facts": [], "foreshadows": [], "chapters": []}

    async def _fake_chat_json(messages, cfg=None, **kw):
        seen.update(kw)
        return {
            "chapter_summary": "本章一句话",
            "new_facts": [{"fact_key": "k1", "content": "c", "fact_type": 0}],
            "new_foreshadows": [],
            "recycled_foreshadows": [],
            "belief_changes": [],
            "emotion_value": 1,
        }

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    monkeypatch.setattr(novel_writer.llm_client, "chat_json", _fake_chat_json)
    monkeypatch.setattr(novel_writer, "_load_ledgers", _fake_ledgers)
    model = asyncio.run(novel_writer._extract_ledgers(None, p, 1, "正文" * 200))
    assert model is not None and model.chapter_summary == "本章一句话"
    assert seen["temperature"] == 0.1 and seen["reasoning_effort"] == "关" and seen["strict"] is True


def test_extract_ledgers_validation_fail_open(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("定稿", 1)
    p.id = 992
    p.main_model = "qwen3:32b"
    recorded: list[tuple] = []

    async def _fake_resolve(db, **kw):
        return {"model": "qwen3:32b", "provider": "ollama"}

    async def _fake_ledgers(db, pid):
        return {"characters": [], "facts": [], "foreshadows": [], "chapters": []}

    async def _fake_chat_json(messages, cfg=None, **kw):
        return {"chapter_summary": ""}  # 缺字段 → 校验失败

    async def _fake_upsert(db, pid, key, content, **kw):
        recorded.append((key, kw.get("fact_type")))

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    monkeypatch.setattr(novel_writer.llm_client, "chat_json", _fake_chat_json)
    monkeypatch.setattr(novel_writer, "_load_ledgers", _fake_ledgers)
    monkeypatch.setattr(novel_writer, "_upsert_fact", _fake_upsert)
    model = asyncio.run(novel_writer._extract_ledgers(None, p, 1, "正文" * 200))
    assert model is None
    assert recorded and recorded[0][0] == "抽取失败@第1章" and recorded[0][1] == novel_writer.AGGREGATE_FACT_TYPE
    assert novel_writer._breaker_check(p.id) is None  # 业务失败不计数


def test_extract_ledgers_model_error_counts_breaker(monkeypatch):
    novel_writer._failure_states.clear()
    p = _project("定稿", 1)
    p.id = 991
    p.main_model = "qwen3:32b"
    recorded: list[tuple] = []

    async def _fake_resolve(db, **kw):
        return {"model": "qwen3:32b", "provider": "ollama"}

    async def _fake_ledgers(db, pid):
        return {"characters": [], "facts": [], "foreshadows": [], "chapters": []}

    async def _fake_chat_json(messages, cfg=None, **kw):
        raise novel_writer.llm_client.ModelCallError("timeout")

    async def _fake_upsert(db, pid, key, content, **kw):
        recorded.append(key)

    monkeypatch.setattr(novel_writer.llm_client, "resolve_chat_config", _fake_resolve)
    monkeypatch.setattr(novel_writer.llm_client, "chat_json", _fake_chat_json)
    monkeypatch.setattr(novel_writer, "_load_ledgers", _fake_ledgers)
    monkeypatch.setattr(novel_writer, "_upsert_fact", _fake_upsert)
    model = asyncio.run(novel_writer._extract_ledgers(None, p, 1, "正文" * 200))
    assert model is None
    assert recorded and recorded[0] == "抽取失败@第1章"
    assert novel_writer._failure_states[p.id][0] == 1
    novel_writer._failure_states.clear()


def test_write_stage_output_finalize_two_pass(monkeypatch):
    from app.schemas.novel_stage import FinalizeExtractOutput, FinalizeOutput

    p = _project("定稿", 3)
    p.id = 990
    ch = NovelChapter(project_id=990, chapter_no=3)
    upserted: list[tuple] = []

    async def _fake_chapter(db, pid, no):
        return ch

    async def _fake_upsert(db, pid, key, content, **kw):
        upserted.append((key, kw.get("fact_type"), kw.get("source_span")))

    async def _fake_extract(db, project, chapter_no, content):
        return FinalizeExtractOutput(
            chapter_summary="本章摘要",
            new_facts=[{"fact_key": "k1", "content": "c", "fact_type": 0}],
            new_foreshadows=[],
            recycled_foreshadows=[],
            belief_changes=[],
            emotion_value=2,
        )

    monkeypatch.setattr(novel_writer, "_get_or_create_chapter", _fake_chapter)
    monkeypatch.setattr(novel_writer, "_upsert_fact", _fake_upsert)
    monkeypatch.setattr(novel_writer, "_extract_ledgers", _fake_extract)
    finalize = FinalizeOutput(content="修订正文" * 200)
    summary = asyncio.run(novel_writer._write_stage_output(None, p, "定稿", finalize))
    assert ch.status == 1 and ch.summary == "本章摘要" and ch.emotion_value == 2
    assert upserted and upserted[0] == ("k1", 0, "第 3 章·定稿")
    assert "新事实 1 条" in summary


def test_write_stage_output_finalize_extract_failure_degraded(monkeypatch):
    from app.schemas.novel_stage import FinalizeOutput

    p = _project("定稿", 3)
    p.id = 989
    ch = NovelChapter(project_id=989, chapter_no=3)

    async def _fake_chapter(db, pid, no):
        return ch

    async def _fake_extract(db, project, chapter_no, content):
        return None

    monkeypatch.setattr(novel_writer, "_get_or_create_chapter", _fake_chapter)
    monkeypatch.setattr(novel_writer, "_extract_ledgers", _fake_extract)
    finalize = FinalizeOutput(content="修订正文" * 200)
    summary = asyncio.run(novel_writer._write_stage_output(None, p, "定稿", finalize))
    assert ch.status == 1 and "台账抽取失败" in summary
