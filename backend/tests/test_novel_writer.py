"""novel_writer 8 环节状态机纯函数测试。"""
import inspect

from app.models import NovelCharacter, NovelChapter, NovelFact, NovelForeshadow, NovelProject
from app.services import novel_writer


def test_next_pointers_setup_stages():
    w = novel_writer
    assert w._next_pointers("构思", 0) == ("深化构思", 0)
    assert w._next_pointers("深化构思", 0) == ("人物种子", 0)
    assert w._next_pointers("人物种子", 0) == ("全书规划", 0)
    # 全书规划完成 → 进入章节框架，且章节指针推进到 1
    assert w._next_pointers("全书规划", 0) == ("章节框架", 1)


def test_next_pointers_chapter_loop():
    w = novel_writer
    assert w._next_pointers("章节框架", 3) == ("初稿", 3)
    assert w._next_pointers("初稿", 3) == ("审查", 3)
    assert w._next_pointers("审查", 3) == ("定稿", 3)
    # 定稿完成 → 回到章节框架，写下一章
    assert w._next_pointers("定稿", 3) == ("章节框架", 4)


def test_build_system_injects_all_ledgers():
    w = novel_writer
    project = NovelProject(name="测试之书", genre="玄幻")
    ledgers = {
        "characters": [NovelCharacter(
            name="主角", personality="坚毅", abilities="无", arc="成长",
            relationships=[{"target": "宿敌", "relation": "仇敌", "note": "灭门之仇"}],
        )],
        "facts": [NovelFact(fact_key="father_alive", value="false")],
        "foreshadows": [NovelForeshadow(name="神秘玉佩", planted_chapter=1, status=0)],
        "chapters": [NovelChapter(chapter_no=1, title="开端", summary="主角觉醒")],
    }
    s = w._build_system(project, ledgers)
    assert "测试之书" in s
    assert "玄幻" in s
    assert "主角" in s
    assert "father_alive" in s and "false" in s
    assert "神秘玉佩" in s
    assert "第 1 章" in s
    # 关系图谱注入
    assert "宿敌" in s and "仇敌" in s and "灭门之仇" in s


def test_fmt_relationships():
    w = novel_writer
    rels = [{"target": "李四", "relation": "宿敌"}, {"target": "王五", "relation": "盟友", "note": "暗中相助"}]
    assert w._fmt_relationships(rels) == "李四（宿敌）；王五（盟友）：暗中相助"
    # 缺 target 的脏数据跳过
    assert w._fmt_relationships([{"relation": "x"}]) == ""
    assert w._fmt_relationships([]) == ""


def test_build_system_role_aware():
    w = novel_writer
    empty = {"characters": [], "facts": [], "foreshadows": [], "chapters": []}
    assert "严格的资深编辑" in w._build_system(NovelProject(name="书", current_stage="审查"), empty)
    assert "文采斐然的小说家" in w._build_system(NovelProject(name="书", current_stage="初稿"), empty)
    # 未知环节回退默认角色
    assert "专业长篇小说作家" in w._build_system(NovelProject(name="书", current_stage=None), empty)


def test_advance_is_async_generator():
    assert inspect.isasyncgenfunction(novel_writer.advance)


def _mk_chapter(no: int) -> NovelChapter:
    return NovelChapter(chapter_no=no, title=f"章{no}", summary=f"第{no}章摘要" * 10)


def test_build_chapter_summaries_tiers():
    w = novel_writer
    # 20 章完成，写第 21 章
    chapters = [_mk_chapter(i) for i in range(1, 21)]
    blocks = w._build_chapter_summaries(chapters, 21)
    text = "\n".join(blocks)
    # 更早章节折叠（1~11 章）
    assert "更早章节" in text and "11 章" in text
    # 早前章节一行梗概（12~18 章）——第 18 章在 [18,20] 区间
    assert "早前章节梗概" in text
    assert "第 18 章" in text
    # 最近 3 章全文（19/20/21? 已完成 19、20）
    assert "最近章节摘要" in text
    assert "第 20 章" in text
    # 更早的章正文摘要不应完整出现
    assert "第1章摘要" not in text and "第 5 章《章5》" not in text


def test_build_chapter_summaries_small():
    w = novel_writer
    chapters = [_mk_chapter(1), _mk_chapter(2)]
    blocks = w._build_chapter_summaries(chapters, 3)
    text = "\n".join(blocks)
    assert "最近章节摘要" in text
    assert "更早章节" not in text and "早前章节梗概" not in text


def test_build_chapter_summaries_empty():
    assert novel_writer._build_chapter_summaries([], 1) == []
