"""app/rag/loader/pdf_loader.py —— PDF 解析器：按页提取文本 + 内嵌图片 OCR，并保留页数元数据。

除了逐页抽取正文文本外，还提取每页内嵌图片（图表 / 扫描件 / 截图里的文字）并 OCR，
把识别出的文字并入对应页文本——让「正文是文字、关键信息在图片里」的 PDF 也能被检索到。

- fail-open：图片提取 / OCR 失败只影响图片文字，不影响正文文本与整条索引流水线。
"""
from __future__ import annotations

import mimetypes

from app.rag.loader.base import BaseLoader, LoadedDocument
from app.rag.loader.image_loader import ocr_image_bytes


class PdfLoader(BaseLoader):
    def load(self, path: str) -> LoadedDocument:
        from pypdf import PdfReader

        reader = PdfReader(path)
        page_blocks: list[str] = []
        image_count = 0
        ocr_count = 0

        for page in reader.pages:
            block = page.extract_text() or ""
            # 提取页内嵌图片并 OCR，失败静默（不影响正文文本）
            try:
                images = page.images or []
            except Exception:  # noqa: BLE001 页面结构异常时 images 属性可能抛错
                images = []
            for img in images:
                data = getattr(img, "data", b"") or b""
                name = getattr(img, "name", "") or ""
                if not data:
                    continue
                image_count += 1
                mime = mimetypes.guess_type(name)[0] or "image/png"
                ocr_text = ocr_image_bytes(data, mime)
                if ocr_text:
                    ocr_count += 1
                    block = f"{block}\n\n{ocr_text}" if block else ocr_text
            page_blocks.append(block)

        text = "\n\n".join(b for b in page_blocks if b)
        segments = [
            {"text": b, "page": i + 1}
            for i, b in enumerate(page_blocks)
            if b
        ]
        return LoadedDocument(
            text=text,
            metadata={
                "type": "pdf",
                "pages": len(reader.pages),
                "embedded_images": image_count,
                "ocr_images": ocr_count,
            },
            segments=segments,
        )
