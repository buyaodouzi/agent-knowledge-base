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
        "characters": [NovelCharacter(name="主角", personality="坚毅", abilities="无", arc="成长")],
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


def test_advance_is_async_generator():
    assert inspect.isasyncgenfunction(novel_writer.advance)
