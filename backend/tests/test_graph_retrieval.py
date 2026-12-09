"""graph_retrieval.py 单测：概念实体命中 → 图谱扩散 → 取切片（fake db 模拟）。"""
import asyncio
from types import SimpleNamespace

from app.services import graph_retrieval


class _Res:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _FakeDB:
    """按 execute 调用顺序返回预设结果（graph_retrieval 内部固定 5 次查询）。"""

    def __init__(self, results):
        self._results = list(results)
        self._idx = 0

    async def execute(self, stmt):
        assert self._idx < len(self._results), "execute 调用次数超出预设"
        res = self._results[self._idx]
        self._idx += 1
        return res


def _node(key, label, doc_id=None):
    return SimpleNamespace(node_key=key, label=label, document_id=doc_id)


def _edge(src, tgt):
    return SimpleNamespace(source_key=src, target_key=tgt)


def _chunk(doc_id, seq, content):
    return SimpleNamespace(document_id=doc_id, seq=seq, content=content)


def _doc(doc_id, name):
    return SimpleNamespace(id=doc_id, name=name)


def test_retrieve_empty_query():
    # 空 query 直接返回空，不触发 db 查询
    assert asyncio.run(graph_retrieval.retrieve_by_graph(None, "", 3)) == []
    assert asyncio.run(graph_retrieval.retrieve_by_graph(None, "   ", 3)) == []


def test_retrieve_no_match():
    db = _FakeDB([
        _Res([_node("concept:高维向量", "高维向量")]),  # 概念节点
        _Res([]),  # 边
    ])
    result = asyncio.run(graph_retrieval.retrieve_by_graph(db, "不存在的实体", 3))
    assert result == []


def test_retrieve_hit_and_topk():
    # 命中 concept:向量数据库 → 扩散到 page:1(document_id=1) → 取 doc 1 的切片（top_k=2）
    db = _FakeDB([
        # 1. 概念节点
        _Res([
            _node("concept:向量数据库", "向量数据库"),
            _node("concept:高维向量", "高维向量"),
        ]),
        # 2. 边（concept:向量数据库 <-> page:1）
        _Res([_edge("concept:向量数据库", "page:1")]),
        # 3. 邻居节点里带 document_id 的
        _Res([_node("page:1", "向量数据库知识页", doc_id=1)]),
        # 4. chunks（doc 1 有 3 条）
        _Res([
            _chunk(1, 0, "切片0"),
            _chunk(1, 1, "切片1"),
            _chunk(1, 2, "切片2"),
        ]),
        # 5. documents
        _Res([_doc(1, "向量数据库.md")]),
    ])
    result = asyncio.run(graph_retrieval.retrieve_by_graph(db, "向量数据库", 2))
    assert len(result) == 2
    assert result[0]["document_id"] == 1
    assert result[0]["document_name"] == "向量数据库.md"
    assert result[0]["chunk_index"] == 0
    assert result[0]["content"] == "切片0"
    assert result[1]["content"] == "切片1"
