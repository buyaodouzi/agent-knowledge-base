"""app/rag/loader/text_loader.py —— 纯文本 / Markdown 解析器。"""
from __future__ import annotations

from pathlib import Path

from app.rag.loader.base import BaseLoader, LoadedDocument


class TextLoader(BaseLoader):
    """直接按 UTF-8 读取文本（md / txt）。"""

    def load(self, path: str) -> LoadedDocument:
        text = Path(path).read_text(encoding="utf-8", errors="ignore")
        return LoadedDocument(text=text, metadata={"type": "text"})
