"""app/rag/splitter/parent_group.py —— 父文档检索（Parent Document Retriever）的子块合并。

经典 Parent Document Retriever 用「小块检索、大块喂给 LLM」两层粒度：
- 小块（child）：切得细，向量化后进向量库，检索精度高（噪声少、定位准）；
- 父块（parent）：把相邻若干小块合并成更大的上下文块，检索命中后回填给 LLM，
  避免「命中一个小块只有孤零零 500 字、缺上下文」的问题。

这里采用最朴素的合并策略：把相邻的 k 个小块按顺序拼成一个父块，
保证每个小块都恰好属于一个父块、顺序确定，无需字符偏移映射。
"""
from __future__ import annotations


def group_children_into_parents(chunks: list[str], k: int) -> list[str]:
    """把相邻的 k 个小块合并成父块（纯函数，便于单测）。

    返回父块正文列表，长度 = ceil(len(chunks) / k)；第 i 个父块 = 第 i*k 到 i*k+k-1 个小块
    以空行拼接。k <= 1 时退化为「每个小块即父块」（返回原列表副本）。
    """
    k = max(1, k)
    return ["\n\n".join(chunks[i : i + k]) for i in range(0, len(chunks), k)]
