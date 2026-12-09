"""graph_retrieval.retrieve_relationships 单测：实体关系问答（direct/path/cooccur + BFS 纯函数）。"""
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
    """按 execute 调用顺序返回预设结果（retrieve_relationships 内部固定 2 次查询）。"""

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


def _edge(src, tgt, rel="相关"):
    return SimpleNamespace(source_key=src, target_key=tgt, relation=rel)


# ---------- _bfs_path 纯函数 ----------


def test_bfs_direct():
    adj = {"A": [("B", "r")], "B": [("A", "r")]}
    assert graph_retrieval._bfs_path(adj, "A", "B", 2) == ["A", "B"]


def test_bfs_multihop():
    adj = {
        "A": [("X", "r1")],
        "X": [("A", "r1"), ("B", "r2")],
        "B": [("X", "r2")],
    }
    assert graph_retrieval._bfs_path(adj, "A", "B", 2) == ["A", "X", "B"]


def test_bfs_no_path():
    adj = {"A": [], "B": []}
    assert graph_retrieval._bfs_path(adj, "A", "B", 2) is None


def test_bfs_max_hops_limit():
    # A-X-Y-B 需要 3 跳，max_hops=2 应找不到
    adj = {
        "A": [("X", "r1")],
        "X": [("A", "r1"), ("Y", "r2")],
        "Y": [("X", "r2"), ("B", "r3")],
        "B": [("Y", "r3")],
    }
    assert graph_retrieval._bfs_path(adj, "A", "B", 2) is None
    assert graph_retrieval._bfs_path(adj, "A", "B", 3) == ["A", "X", "Y", "B"]


def test_bfs_self():
    assert graph_retrieval._bfs_path({}, "A", "A", 2) == ["A"]


# ---------- _describe_path 纯函数 ----------


def test_describe_direct():
    path = ["concept:A", "concept:B"]
    labels = {"concept:A": "向量数据库", "concept:B": "Qdrant"}
    adj = {"concept:A": [("concept:B", "使用")]}
    out = graph_retrieval._describe_path(path, labels, adj, "direct")
    assert out["source"] == "向量数据库"
    assert out["target"] == "Qdrant"
    assert out["relation"] == "使用"
    assert out["kind"] == "direct"
    assert out["description"] == "向量数据库 与 Qdrant 的关系：使用"


def test_describe_multihop():
    path = ["concept:A", "concept:X", "concept:B"]
    labels = {"concept:A": "A", "concept:X": "X", "concept:B": "B"}
    adj = {
        "concept:A": [("concept:X", "r1")],
        "concept:X": [("concept:B", "r2")],
    }
    out = graph_retrieval._describe_path(path, labels, adj, "path")
    assert out["relation"] == "r1 / r2"
    assert out["path"] == ["A", "X", "B"]
    assert "r1" in out["description"] and "r2" in out["description"]


# ---------- retrieve_relationships 集成 ----------


def test_relationships_empty_query():
    assert asyncio.run(graph_retrieval.retrieve_relationships(None, "", 3)) == []
    assert asyncio.run(graph_retrieval.retrieve_relationships(None, "   ", 3)) == []


def test_relationships_less_than_two_entities():
    db = _FakeDB([
        _Res([_node("concept:向量数据库", "向量数据库")]),  # 只有 1 个概念节点
        _Res([]),
    ])
    assert asyncio.run(graph_retrieval.retrieve_relationships(db, "向量数据库", 3)) == []


def test_relationships_direct():
    db = _FakeDB([
        _Res([
            _node("concept:向量数据库", "向量数据库"),
            _node("concept:Qdrant", "Qdrant"),
        ]),
        _Res([_edge("concept:向量数据库", "concept:Qdrant", "使用")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "向量数据库和Qdrant的关系", 3))
    assert len(out) == 1
    assert out[0]["source"] == "向量数据库"
    assert out[0]["target"] == "Qdrant"
    assert out[0]["relation"] == "使用"
    assert out[0]["kind"] == "direct"


def test_relationships_path():
    # A-X-B 多跳：query 命中 A、B，经中间实体 X 连成路径
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:X", "X"),
            _node("concept:B", "B"),
        ]),
        _Res([
            _edge("concept:A", "concept:X", "r1"),
            _edge("concept:X", "concept:B", "r2"),
        ]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B的关系", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "path"
    assert out[0]["path"] == ["A", "X", "B"]
    assert out[0]["relation"] == "r1 / r2"


def test_relationships_cooccur():
    # A、B 无关系边，但同属 page:1 → 共现回退
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:B", "B"),
        ]),
        _Res([
            _edge("page:1", "concept:A", "包含"),
            _edge("page:1", "concept:B", "包含"),
        ]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "cooccur"
    assert out[0]["relation"] == "同属知识页"


def test_relationships_prefer_direct_over_cooccur():
    # 既有直接边、又同属一个 page → 优先直接关系，不输出共现
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:B", "B"),
        ]),
        _Res([
            _edge("concept:A", "concept:B", "依赖"),
            _edge("page:1", "concept:A", "包含"),
            _edge("page:1", "concept:B", "包含"),
        ]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "direct"
    assert out[0]["relation"] == "依赖"


# ---------- answer_relationships（关系转自然语言，LLM fail-open） ----------


def test_answer_relationships_empty():
    assert asyncio.run(graph_retrieval.answer_relationships(None, "q", [])) is None


def test_answer_relationships_no_cfg(monkeypatch):
    async def _resolve(db):
        return None

    monkeypatch.setattr(graph_retrieval.llm_client, "resolve_chat_config", _resolve)
    rels = [{"source": "A", "target": "B", "relation": "使用", "path": ["A", "B"]}]
    assert asyncio.run(graph_retrieval.answer_relationships(None, "A和B", rels)) is None


def test_answer_relationships_ok(monkeypatch):
    async def _resolve(db):
        return {"api_key": "k", "base_url": "http://x"}

    async def _chat(messages, **kwargs):
        return "向量数据库通过Qdrant实现混合检索"

    monkeypatch.setattr(graph_retrieval.llm_client, "resolve_chat_config", _resolve)
    monkeypatch.setattr(graph_retrieval.llm_client, "chat", _chat)
    rels = [
        {
            "source": "向量数据库",
            "target": "Qdrant",
            "relation": "使用",
            "path": ["向量数据库", "Qdrant"],
        }
    ]
    out = asyncio.run(
        graph_retrieval.answer_relationships(None, "向量数据库和Qdrant什么关系", rels)
    )
    assert out == "向量数据库通过Qdrant实现混合检索"


def test_answer_relationships_chat_fails(monkeypatch):
    async def _resolve(db):
        return {"api_key": "k"}

    async def _chat(messages, **kwargs):
        return None

    monkeypatch.setattr(graph_retrieval.llm_client, "resolve_chat_config", _resolve)
    monkeypatch.setattr(graph_retrieval.llm_client, "chat", _chat)
    rels = [{"source": "A", "target": "B", "relation": "使用", "path": ["A", "B"]}]
    assert asyncio.run(graph_retrieval.answer_relationships(None, "q", rels)) is None
