"""app/rag/splitter/recursive_splitter.py —— 递归字符切片（中文适配）。

按分隔符层级递归切分：优先在段落/句子边界断开，尽量保证语义完整；
参数 chunk_size / chunk_overlap 来自配置（知识库可覆盖）。
"""
from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_text(text: str, chunk_size: int = 600, chunk_overlap: int = 60) -> list[str]:
    """递归切分，返回非空切片列表。"""
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return [c for c in splitter.split_text(text) if c.strip()]
