"""test_parent_group.py —— 父文档检索（Parent Document Retriever）的子块合并纯函数单测。"""
from app.rag.splitter.parent_group import group_children_into_parents


def test_group_even_split():
    """恰好整除：4 小块 k=2 → 2 父块，各拼 2 小块。"""
    chunks = ["a", "b", "c", "d"]
    assert group_children_into_parents(chunks, 2) == ["a\n\nb", "c\n\nd"]


def test_group_uneven_tail():
    """不能整除：5 小块 k=2 → 3 父块，末块只含 1 小块。"""
    chunks = ["a", "b", "c", "d", "e"]
    assert group_children_into_parents(chunks, 2) == ["a\n\nb", "c\n\nd", "e"]


def test_group_k1_identity():
    """k=1 退化为「每小块即父块」，且返回新列表（不改原列表）。"""
    chunks = ["x", "y"]
    result = group_children_into_parents(chunks, 1)
    assert result == ["x", "y"]
    assert result is not chunks


def test_group_k_zero_or_negative_clamps_to_one():
    """k<=0 钳到 1，不出现除零/空分组。"""
    chunks = ["a", "b"]
    assert group_children_into_parents(chunks, 0) == ["a", "b"]
    assert group_children_into_parents(chunks, -3) == ["a", "b"]


def test_group_empty():
    """空列表返回空列表。"""
    assert group_children_into_parents([], 4) == []


def test_group_large_k_single_parent():
    """k 超过小块数时全部拼成一个父块。"""
    chunks = ["一", "二", "三"]
    assert group_children_into_parents(chunks, 100) == ["一\n\n二\n\n三"]
