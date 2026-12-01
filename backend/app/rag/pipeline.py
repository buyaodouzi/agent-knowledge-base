"""app/rag/pipeline.py —— 索引流水线：解析 → 切分。

向量化与入库由接口层编排（需要 db session 写入 chunk、拿 chunk_id），
这里只负责「文件 → 切片文本」这一步，保持纯函数、便于复用与测试。
"""
from __future__ import annotations

from app.rag.loader import get_loader
from app.rag.splitter import split_text


def extract_chunks(file_path: str, ext: str) -> list[str]:
    """解析文档并按递归切分，返回切片文本列表。"""
    loader = get_loader(ext)
    doc = loader.load(file_path)
    return split_text(doc.text)
