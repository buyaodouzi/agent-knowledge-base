"""app/rag/splitter/semantic_splitter.py —— 语义切片（异步）。

思路：先按句子边界切分，再对每个句子做向量化，计算相邻句子的余弦相似度，
在相似度低谷（语义边界）处断开；随后按 chunk_size 上限把句子合并成切片。

相比固定长度递归切片，语义切片尽量让每个 chunk 内部语义连贯，
减少「一句话被拦腰截断、跨主题硬拼」的情况，从而提升召回质量。

依赖：需要一个实现了 embed_batch 的嵌入对象（app.rag.embedding.BaseEmbedding）。
"""
from __future__ import annotations

import re

import numpy as np

# 中文句末标点 + 英文感叹/问号 + 换行；英文句点「.」刻意不参与，
# 避免把小数/缩写/文件名误切。对以中文为主的文档足够。
_SENT_END = re.compile(r"(?<=[。！？!?；;\n])")


def _split_sentences(text: str) -> list[str]:
    """按句末标点切分句子（保留标点），返回非空句列表。"""
    return [p.strip() for p in _SENT_END.split(text) if p.strip()]


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    """两向量余弦相似度（未归一化时也正确）。"""
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def _hard_chunk(text: str, size: int) -> list[str]:
    """对超过 chunk_size 的单句/段落做兜底字符级切分。"""
    if len(text) <= size:
        return [text]
    return [text[i : i + size] for i in range(0, len(text), size)]


async def split_text_semantic(
    text: str,
    embedding,  # BaseEmbedding
    chunk_size: int = 500,
    threshold: float = 0.5,
) -> list[str]:
    """语义切片，返回非空切片列表。

    参数：
      text:        待切分文本
      embedding:   嵌入对象（需实现 embed_batch(texts, batch_size)）
      chunk_size:  切片字符上限
      threshold:   相邻句余弦相似度低于该值则视为语义边界
    """
    sentences = _split_sentences(text)
    if not sentences:
        return []
    if len(sentences) == 1:
        return [c for c in _hard_chunk(sentences[0], chunk_size) if c.strip()]

    # 1. 句子向量化（批量）
    vecs = await embedding.embed_batch(sentences)
    arrs = [np.asarray(v, dtype=float) for v in vecs]

    # 2. 相邻句相似度 → 断点集合（断点 i 表示在第 i 句与第 i+1 句之间断开）
    sims = [_cosine(arrs[i], arrs[i + 1]) for i in range(len(arrs) - 1)]
    breaks = {i for i, s in enumerate(sims) if s < threshold}

    # 3. 按断点 + chunk_size 合并句子
    merged: list[str] = []
    buf: list[str] = []
    buf_len = 0
    for i, s in enumerate(sentences):
        if buf:
            at_boundary = (i - 1) in breaks
            over_size = buf_len + len(s) > chunk_size
            if at_boundary or over_size:
                merged.append("".join(buf))
                buf, buf_len = [], 0
        buf.append(s)
        buf_len += len(s)
    if buf:
        merged.append("".join(buf))

    # 4. 兜底：仍有超长切片则字符级切开
    out: list[str] = []
    for c in merged:
        out.extend(_hard_chunk(c, chunk_size))
    return [c for c in out if c.strip()]
