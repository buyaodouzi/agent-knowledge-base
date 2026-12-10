"""test_reindex.py —— 增量重索引（content_hash）单元测试。

覆盖：_content_hash 的 sha256 十六进制、确定性、内容区分性。
（增量重索引的端到端行为由 tmp_test_reindex.py 在容器内验证。）
"""
from app.api.v1.documents import _content_hash


def test_content_hash_is_sha256_hex():
    h = _content_hash("hello")
    assert len(h) == 64
    assert all(c in "0123456789abcdef" for c in h)


def test_content_hash_deterministic():
    assert _content_hash("增量重索引") == _content_hash("增量重索引")


def test_content_hash_differs_by_content():
    assert _content_hash("abc") != _content_hash("abd")


def test_content_hash_empty_is_known():
    # 空串的 sha256 是固定值，校验实现用的是 utf-8 + 标准 sha256
    import hashlib
    assert _content_hash("") == hashlib.sha256(b"").hexdigest()
