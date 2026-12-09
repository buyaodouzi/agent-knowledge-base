"""bm25.py 单测：轻量分词（ASCII 词 + 中文 unigram/bigram）与稀疏编码。"""
from app.rag import bm25


def test_tokenize_ascii():
    assert bm25.tokenize("Hello World123") == ["hello", "world123"]


def test_tokenize_cjk_bigram():
    # "机器学习" → 单字 机/器/学/习 + 二字组 机器/器学/学习
    assert bm25.tokenize("机器学习") == ["机", "器", "学", "习", "机器", "器学", "学习"]


def test_tokenize_mixed():
    assert bm25.tokenize("AB学习") == ["ab", "学", "习", "学习"]


def test_tokenize_empty():
    assert bm25.tokenize("") == []
    assert bm25.tokenize(None) == []


def test_encode_sparse_empty():
    assert bm25.encode_sparse("") == ([], [])


def test_encode_sparse_shape_and_tf():
    # "机器学习机器学习"：每个单字出现 2 次
    indices, values = bm25.encode_sparse("机器学习机器学习")
    assert len(indices) == len(values)
    tf = dict(zip(indices, values))
    # 单字"机"的 term id 词频应为 2.0
    assert tf[bm25._term_id("机")] == 2.0
    assert tf[bm25._term_id("习")] == 2.0
    # 二字组"机器"出现 2 次
    assert tf[bm25._term_id("机器")] == 2.0


def test_term_id_stable():
    assert bm25._term_id("机") == bm25._term_id("机")
    assert bm25._term_id("机") != bm25._term_id("器")
    # uint32 范围
    assert 0 <= bm25._term_id("机") < 2**32
