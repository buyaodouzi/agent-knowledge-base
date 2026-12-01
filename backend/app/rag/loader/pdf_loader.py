"""app/rag/loader/pdf_loader.py —— PDF 解析器：按页提取文本并保留页数元数据。"""
from __future__ import annotations

from app.rag.loader.base import BaseLoader, LoadedDocument


class PdfLoader(BaseLoader):
    def load(self, path: str) -> LoadedDocument:
        from pypdf import PdfReader

        reader = PdfReader(path)
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        return LoadedDocument(text=text, metadata={"type": "pdf", "pages": len(reader.pages)})
