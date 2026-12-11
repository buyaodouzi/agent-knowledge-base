"""graph_retrieval.reason_relations 单测：方向语义多跳推理（有向邻接 + 可传递边剪枝 + 上游/下游）。"""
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
    """按 execute 调用顺序返回预设结果（reason_relations 内部固定 2 次查询 + 可选 1 次证据查询）。"""

    def __init__(self, results):
        self._results = list(results)
        self._idx = 0

    async def execute(self, stmt):
        assert self._idx < len(self._results), "execute 调用次数超出预设"
        res = self._results[self._idx]
        self._idx += 1
        return res


def _node(key, label):
    return SimpleNamespace(node_key=key, label=label)


def _edge(src, tgt, rel="相关", document_id=None):
    return SimpleNamespace(
        source_key=src, target_key=tgt, relation=rel, document_id=document_id
    )


def _doc(id, name):
    return SimpleNamespace(id=id, name=name)


# ---------- _is_transitive 纯函数 ----------


def test_is_transitive():
    assert graph_retrieval._is_transitive("使用") is True
    assert graph_retrieval._is_transitive("依赖") is True
    assert graph_retrieval._is_transitive("影响") is True
    assert graph_retrieval._is_transitive("调用") is True
    assert graph_retrieval._is_transitive("包含") is False
    assert graph_retrieval._is_transitive("来源于") is False
    assert graph_retrieval._is_transitive("相关") is False
    assert graph_retrieval._is_transitive("同属知识页") is False
    assert graph_retrieval._is_transitive(None) is False  # 缺省 rel 视为「相关」不可传递
    assert graph_retrieval._is_transitive("") is False


# ---------- _reachable_directed 纯函数 ----------


def test_reachable_downstream():
    # A -使用-> X -依赖-> B：A 的下游 = X(1跳)、B(2跳)
    adj = {
        "concept:A": [("concept:X", "使用", None)],
        "concept:X": [("concept:B", "依赖", None)],
    }
    out = graph_retrieval._reachable_directed(adj, "concept:A", 3)
    assert out == [
        ("concept:X", 1, ["concept:A", "concept:X"], ["使用"], []),
        ("concept:B", 2, ["concept:A", "concept:X", "concept:B"], ["使用", "依赖"], []),
    ]


def test_reachable_prunes_nontransitive():
    # A -包含-> X -使用-> B：包含不可传递，A 应到不了 X/B
    adj = {
        "concept:A": [("concept:X", "包含", None)],
        "concept:X": [("concept:B", "使用", None)],
    }
    assert graph_retrieval._reachable_directed(adj, "concept:A", 3) == []


def test_reachable_max_hops():
    # A-X-Y-B 三跳链，max_hops=2 只能到 X、Y
    adj = {
        "concept:A": [("concept:X", "r1", None)],
        "concept:X": [("concept:Y", "r2", None)],
        "concept:Y": [("concept:B", "r3", None)],
    }
    out = graph_retrieval._reachable_directed(adj, "concept:A", 2)
    assert [(t, h) for t, h, _, _, _ in out] == [("concept:X", 1), ("concept:Y", 2)]


def test_reachable_visited_no_cycle():
    # A-X-A 环：visited 防重复/防死循环
    adj = {
        "concept:A": [("concept:X", "使用", None)],
        "concept:X": [("concept:A", "使用", None)],
    }
    out = graph_retrieval._reachable_directed(adj, "concept:A", 3)
    assert [(t, h) for t, h, _, _, _ in out] == [("concept:X", 1)]


def test_reachable_empty():
    assert graph_retrieval._reachable_directed({}, "concept:A", 3) == []


# ---------- reason_relations 集成 ----------


def test_reason_empty_query():
    assert asyncio.run(graph_retrieval.reason_relations(None, "")) == []
    assert asyncio.run(graph_retrieval.reason_relations(None, "   ")) == []


def test_reason_no_match():
    db = _FakeDB([_Res([_node("concept:A", "A")]), _Res([])])
    assert asyncio.run(graph_retrieval.reason_relations(db, "不存在的实体")) == []


def test_reason_downstream():
    # A 使用 B、A 依赖 C（正向边）：A 的下游 = B、C
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:B", "B"),
            _node("concept:C", "C"),
        ]),
        _Res([
            _edge("concept:A", "concept:B", "使用"),
            _edge("concept:A", "concept:C", "依赖"),
        ]),
    ])
    out = asyncio.run(graph_retrieval.reason_relations(db, "A的下游", "downstream"))
    assert len(out) == 2
    assert out[0]["target"] == "B"
    assert out[0]["hops"] == 1
    assert out[0]["relation"] == "使用"
    assert out[0]["direction"] == "downstream"
    assert out[1]["target"] == "C"


def test_reason_upstream():
    # A 使用 B（正向边 A→B）：B 的上游 = A
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "使用")]),
    ])
    out = asyncio.run(graph_retrieval.reason_relations(db, "B的上游", "upstream"))
    assert len(out) == 1
    assert out[0]["source"] == "B"
    assert out[0]["target"] == "A"
    assert out[0]["relation"] == "使用"
    assert out[0]["direction"] == "upstream"


def test_reason_direction_auto():
    # 未显式指定 direction，query 含「上游」→ 自动 upstream
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "依赖")]),
    ])
    out = asyncio.run(graph_retrieval.reason_relations(db, "B的上游有哪些"))
    assert len(out) == 1
    assert out[0]["direction"] == "upstream"
    assert out[0]["target"] == "A"


def test_reason_direction_auto_default_downstream():
    # query 无方向关键词 → 默认 downstream
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "使用")]),
    ])
    out = asyncio.run(graph_retrieval.reason_relations(db, "A影响谁"))
    assert len(out) == 1
    assert out[0]["direction"] == "downstream"
    assert out[0]["target"] == "B"


def test_reason_multihop_chain():
    # A 使用 X，X 依赖 B：A 的下游 2 跳可达 B
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:X", "X"),
            _node("concept:B", "B"),
        ]),
        _Res([
            _edge("concept:A", "concept:X", "使用"),
            _edge("concept:X", "concept:B", "依赖"),
        ]),
    ])
    out = asyncio.run(graph_retrieval.reason_relations(db, "A的下游", "downstream", max_hops=3))
    assert len(out) == 2
    assert out[0]["target"] == "X"
    assert out[0]["hops"] == 1
    assert out[1]["target"] == "B"
    assert out[1]["hops"] == 2
    assert out[1]["relation"] == "使用 -> 依赖"
    assert out[1]["path"] == ["A", "X", "B"]


def test_reason_prunes_nontransitive_edge():
    # A -包含-> B：包含不可传递 → 下游为空
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "包含")]),
    ])
    assert asyncio.run(graph_retrieval.reason_relations(db, "A的下游", "downstream")) == []


def test_reason_evidence():
    # 边带 document_id → evidence 溯源
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "使用", document_id=7)]),
        _Res([_doc(7, "架构.md")]),
    ])
    out = asyncio.run(graph_retrieval.reason_relations(db, "A的下游", "downstream"))
    assert len(out) == 1
    assert out[0]["evidence"] == [{"document_id": 7, "document_name": "架构.md"}]


def test_reason_alias_match():
    # query 用英文缩写 AI，命中「人工智能」实体再求下游
    db = _FakeDB([
        _Res([_node("concept:人工智能", "人工智能"), _node("concept:机器学习", "机器学习")]),
        _Res([_edge("concept:人工智能", "concept:机器学习", "包含")]),
    ])
    # 「包含」不可传递 → 无下游（但匹配成功、剪枝生效）
    assert asyncio.run(graph_retrieval.reason_relations(db, "AI的下游", "downstream")) == []
