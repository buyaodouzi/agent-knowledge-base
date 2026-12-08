"""app/rag/loader/__init__.py —— 解析器工厂：按扩展名返回对应解析器。"""
from app.rag.loader.base import BaseLoader, LoadedDocument
from app.rag.loader.docx_loader import DocxLoader
from app.rag.loader.image_loader import IMAGE_EXTS, ImageLoader
from app.rag.loader.pdf_loader import PdfLoader
from app.rag.loader.text_loader import TextLoader


def get_loader(ext: str) -> BaseLoader:
    """按扩展名返回解析器。"""
    ext = (ext or "").lower().lstrip(".")
    if ext == "pdf":
        return PdfLoader()
    if ext == "docx":
        return DocxLoader()
    if ext in ("md", "txt", "markdown"):
        return TextLoader()
    if ext in IMAGE_EXTS:
        return ImageLoader()
    raise ValueError(f"不支持的文档类型: {ext}")


__all__ = ["BaseLoader", "LoadedDocument", "get_loader", "IMAGE_EXTS"]
