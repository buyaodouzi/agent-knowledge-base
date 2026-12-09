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


def _edge(src, tgt, rel="相关", document_id=None):
    return SimpleNamespace(
        source_key=src, target_key=tgt, relation=rel, document_id=document_id
    )


def _doc(id, name):
    return SimpleNamespace(id=id, name=name)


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


def test_describe_reverse_direction():
    # 反向遍历（edge_dir 标 reverse）→ 关系文本加「（反向）」，避免「A 使用 B」误说成「B 使用 A」
    path = ["concept:B", "concept:A"]
    labels = {"concept:A": "向量数据库", "concept:B": "Qdrant"}
    adj = {"concept:B": [("concept:A", "使用")]}
    edge_dir = {("concept:B", "concept:A"): "reverse"}
    out = graph_retrieval._describe_path(path, labels, adj, "direct", edge_dir)
    assert out["relation"] == "使用（反向）"
    assert out["description"] == "Qdrant 与 向量数据库 的关系：使用（反向）"


def test_describe_forward_direction_unmarked():
    # 正向遍历（无 edge_dir 或标 forward）→ 不加「（反向）」
    path = ["concept:A", "concept:B"]
    labels = {"concept:A": "向量数据库", "concept:B": "Qdrant"}
    adj = {"concept:A": [("concept:B", "使用")]}
    out = graph_retrieval._describe_path(path, labels, adj, "direct")
    assert out["relation"] == "使用"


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
    # A、B 无关系边，但同属 page:1 → 共现回退（证据 = page:1 的来源文档）
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:B", "B"),
        ]),
        _Res([
            _edge("page:1", "concept:A", "包含"),
            _edge("page:1", "concept:B", "包含"),
        ]),
        _Res([_doc(1, "向量库.md")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "cooccur"
    assert out[0]["relation"] == "同属知识页"
    assert out[0]["evidence"] == [{"document_id": 1, "document_name": "向量库.md"}]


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


def test_relationships_direct_evidence():
    # 关系边带 document_id → evidence 溯源到来源文档
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "使用", document_id=7)]),
        _Res([_doc(7, "架构.md")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "direct"
    assert out[0]["evidence"] == [{"document_id": 7, "document_name": "架构.md"}]


def test_relationships_path_evidence():
    # 多跳路径：各边来自不同文档 → evidence 聚合去重排序
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:X", "X"),
            _node("concept:B", "B"),
        ]),
        _Res([
            _edge("concept:A", "concept:X", "r1", document_id=7),
            _edge("concept:X", "concept:B", "r2", document_id=8),
        ]),
        _Res([_doc(7, "a.md"), _doc(8, "b.md")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "path"
    assert out[0]["evidence"] == [
        {"document_id": 7, "document_name": "a.md"},
        {"document_id": 8, "document_name": "b.md"},
    ]


def test_relationships_no_evidence_when_edge_has_no_doc():
    # 旧边（无 document_id）→ evidence 为空，且不触发 Document 查询（仅 2 次 execute）
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "相关")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A和B", 3))
    assert len(out) == 1
    assert out[0]["evidence"] == []


def test_relationships_reverse_direction():
    # 关系边 A→B「使用」（有向）；命中顺序 B 在前 → 路径 B→A 反向遍历 → 标「（反向）」
    db = _FakeDB([
        _Res([_node("concept:B", "B"), _node("concept:A", "A")]),
        _Res([_edge("concept:A", "concept:B", "使用")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "B和A", 3))
    assert len(out) == 1
    assert out[0]["source"] == "B"
    assert out[0]["target"] == "A"
    assert out[0]["relation"] == "使用（反向）"


def test_relationships_weighting_direct_before_cooccur():
    # 路径加权：direct 关系排在 cooccur 之前（即使 cooccur 的实体对先被匹配）
    db = _FakeDB([
        _Res([
            _node("concept:A", "A"),
            _node("concept:B", "B"),
            _node("concept:C", "C"),
        ]),
        _Res([
            _edge("concept:A", "concept:C", "依赖"),
            _edge("page:1", "concept:A", "包含"),
            _edge("page:1", "concept:B", "包含"),
        ]),
        _Res([_doc(1, "向量库.md")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "A B C", 5))
    assert len(out) == 2
    assert out[0]["kind"] == "direct"
    assert out[0]["relation"] == "依赖"
    assert out[1]["kind"] == "cooccur"
    assert out[1]["relation"] == "同属知识页"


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


# ---------- 实体归一化 / 别名 ----------


def test_normalize_entity():
    assert graph_retrieval._normalize_entity("ＡＩ") == "ai"  # 全角 → 半角 + 小写
    assert graph_retrieval._normalize_entity("Qdrant") == "qdrant"
    assert graph_retrieval._normalize_entity("  Qdrant ") == "qdrant"
    assert graph_retrieval._normalize_entity("ＡＩ　机器学习") == "ai 机器学习"  # 全角空格
    assert graph_retrieval._normalize_entity("") == ""


def test_entity_spellings():
    # label 是别名 → 展开到规范名
    assert graph_retrieval._entity_spellings("AI") == {"ai", "人工智能"}
    # label 是规范名 → 补上该规范名的所有别名
    assert graph_retrieval._entity_spellings("人工智能") == {
        "人工智能",
        "ai",
        "artificial intelligence",
    }
    # 多别名
    assert graph_retrieval._entity_spellings("向量数据库") == {
        "向量数据库",
        "矢量数据库",
        "vector database",
    }


def test_match_entity():
    # 别名命中：query 写 AI，命中「人工智能」实体
    assert graph_retrieval._match_entity("用ai做推荐", "人工智能") is True
    # 大小写归一
    assert graph_retrieval._match_entity("qdrant", "Qdrant") is True
    # 短 query 不应因别名「ai」而误配「人工智能」（方向2只对规范名生效）
    assert graph_retrieval._match_entity("a", "人工智能") is False
    assert graph_retrieval._match_entity("数据", "向量数据库") is True  # query 是规范名子串


def test_relationships_alias():
    # query 用英文缩写 AI/ML，仍能命中中文实体并给出关系
    db = _FakeDB([
        _Res([
            _node("concept:人工智能", "人工智能"),
            _node("concept:机器学习", "机器学习"),
        ]),
        _Res([_edge("concept:人工智能", "concept:机器学习", "属于")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "AI和ML的关系", 3))
    assert len(out) == 1
    assert out[0]["source"] == "人工智能"
    assert out[0]["target"] == "机器学习"
    assert out[0]["relation"] == "属于"
    assert out[0]["kind"] == "direct"


def test_relationships_fullwidth_normalize():
    # 全角英文/数字 query 归一化后命中实体
    db = _FakeDB([
        _Res([_node("concept:A", "A"), _node("concept:B", "B")]),
        _Res([_edge("concept:A", "concept:B", "相关")]),
    ])
    out = asyncio.run(graph_retrieval.retrieve_relationships(db, "Ａ和Ｂ", 3))
    assert len(out) == 1
    assert out[0]["kind"] == "direct"
