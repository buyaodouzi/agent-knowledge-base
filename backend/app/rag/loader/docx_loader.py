"""app/rag/loader/docx_loader.py —— Word（docx）解析器。"""
from __future__ import annotations

from app.rag.loader.base import BaseLoader, LoadedDocument


class DocxLoader(BaseLoader):
    def load(self, path: str) -> LoadedDocument:
        from docx import Document as DocxDocument

        doc = DocxDocument(path)
        text = "\n\n".join(p.text for p in doc.paragraphs)
        return LoadedDocument(text=text, metadata={"type": "docx"})
