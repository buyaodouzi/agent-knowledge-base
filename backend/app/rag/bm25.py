"""app/rag/bm25.py —— BM25 稀疏向量编码（无第三方分词依赖）。

混合检索需要一路「关键词」召回来补稠密向量的短板（专有名词、编号、精确词面）。
这里用轻量自实现分词 + 词频稀疏向量，配合 Qdrant 的稀疏向量索引与 IDF 修正，
在「不引入 jieba / rank_bm25 等额外依赖」的前提下拿到 BM25 风格的词面匹配。

分词策略（中文优先，兼顾英文）：
  - ASCII 单词：按 [a-z0-9]+ 切小写；
  - 中文：连续汉字串 → 单字（unigram）+ 相邻二字（bigram），
    bigram 能捕捉「机器学习 / 向量检索」这类词面组合，unigram 兜底单字查询。

产出的 (indices, values) 直接作为 Qdrant 稀疏向量的 indices/values 使用，
索引号由 token 的 MD5 前 4 字节映射到 uint32，进程间稳定、无需持久化词表。
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter

_ASCII = re.compile(r"[a-z0-9]+")
_CJK = re.compile(r"[\u4e00-\u9fff]+")


def tokenize(text: str) -> list[str]:
    """轻量分词：英文小写单词 + 中文单字/二字组。"""
    lower = (text or "").lower()
    tokens: list[str] = _ASCII.findall(lower)
    for run in _CJK.findall(lower):
        tokens.extend(run)  # unigram
        if len(run) >= 2:
            tokens.extend(run[i : i + 2] for i in range(len(run) - 1))  # bigram
    return tokens


def _term_id(token: str) -> int:
    """token → uint32 稳定索引（MD5 前 4 字节）。"""
    return int.from_bytes(hashlib.md5(token.encode("utf-8")).digest()[:4], "big")


def encode_sparse(text: str) -> tuple[list[int], list[float]]:
    """文本 → (indices, values)。values 为词频 TF，IDF 交给 Qdrant 修正。"""
    counts = Counter(tokenize(text))
    if not counts:
        return [], []
    indices: list[int] = []
    values: list[float] = []
    for tok, cnt in counts.items():
        indices.append(_term_id(tok))
        values.append(float(cnt))
    return indices, values
