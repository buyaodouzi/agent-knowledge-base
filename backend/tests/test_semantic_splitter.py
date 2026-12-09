"""semantic_splitter.py 单测：句子切分、余弦相似度、语义边界合并。"""
import asyncio

from app.rag.splitter import semantic_splitter


def test_split_sentences():
    assert semantic_splitter._split_sentences("第一句。第二句！第三句？") == [
        "第一句。",
        "第二句！",
        "第三句？",
    ]


def test_split_sentences_newline():
    # 换行是句末边界；每个句子 strip 掉首尾空白（含换行）
    assert semantic_splitter._split_sentences("第一行\n第二行") == ["第一行", "第二行"]


def test_split_sentences_empty():
    assert semantic_splitter._split_sentences("") == []


def test_cosine_same():
    import numpy as np

    assert semantic_splitter._cosine(np.array([1.0, 0.0]), np.array([1.0, 0.0])) == 1.0


def test_cosine_orthogonal():
    import numpy as np

    assert semantic_splitter._cosine(np.array([1.0, 0.0]), np.array([0.0, 1.0])) == 0.0


def test_cosine_zero_vector():
    import numpy as np

    assert semantic_splitter._cosine(np.array([0.0, 0.0]), np.array([1.0, 0.0])) == 0.0


def test_hard_chunk():
    assert semantic_splitter._hard_chunk("12345", 2) == ["12", "34", "5"]
    assert semantic_splitter._hard_chunk("12", 2) == ["12"]


class _FakeEmbedding:
    def __init__(self, vecs):
        self._vecs = vecs

    async def embed_batch(self, texts):
        return [self._vecs[i] for i in range(len(texts))]


def test_split_semantic_single_sentence():
    emb = _FakeEmbedding([[1.0, 0.0]])
    # 单句超长 → 硬切
    result = asyncio.run(semantic_splitter.split_text_semantic("12345", emb, chunk_size=2))
    assert result == ["12", "34", "5"]


def test_split_semantic_break_at_boundary():
    # s0 与 s1 相似（不切），s1 与 s2 不相似（切）
    emb = _FakeEmbedding([[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]])
    result = asyncio.run(
        semantic_splitter.split_text_semantic("甲。乙。丙。", emb, chunk_size=100, threshold=0.5)
    )
    # 甲+乙合并，丙单独
    assert result == ["甲。乙。", "丙。"]


def test_split_semantic_empty():
    emb = _FakeEmbedding([])
    assert asyncio.run(semantic_splitter.split_text_semantic("", emb)) == []
