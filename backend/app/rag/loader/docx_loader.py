"""app/rag/loader/docx_loader.py —— Word（docx）解析器：段落文本 + 内嵌图片 OCR。

除了抽取段落文本外，还遍历 docx 包内所有图片部件（word/media/*）并 OCR，
把识别出的文字并入正文——让「正文是文字、关键信息在图片里」的 Word 文档也能被检索到。

- fail-open：图片提取 / OCR 失败只影响图片文字，不影响正文文本与整条索引流水线。
"""
from __future__ import annotations

from app.rag.loader.base import BaseLoader, LoadedDocument
from app.rag.loader.image_loader import ocr_image_bytes


class DocxLoader(BaseLoader):
    def load(self, path: str) -> LoadedDocument:
        from docx import Document as DocxDocument

        doc = DocxDocument(path)
        text = "\n\n".join(p.text for p in doc.paragraphs)
        segments = [
            {"text": p.text, "para": i + 1}
            for i, p in enumerate(doc.paragraphs)
            if (p.text or "").strip()
        ]

        # 遍历包内图片部件（word/media/*）并 OCR，失败静默
        ocr_parts: list[str] = []
        image_count = 0
        ocr_count = 0
        try:
            for part in doc.part.package.iter_parts():
                if not (part.content_type or "").startswith("image/"):
                    continue
                # 只取正文图片（/word/media/*），跳过缩略图等元数据图片（docProps/thumbnail.*）
                pn = str(getattr(part, "partname", "") or "")
                if not pn.startswith("/word/media/"):
                    continue
                blob = getattr(part, "blob", b"") or b""
                if not blob:
                    continue
                image_count += 1
                ocr_text = ocr_image_bytes(blob, part.content_type)
                if ocr_text:
                    ocr_count += 1
                    ocr_parts.append(ocr_text)
        except Exception:  # noqa: BLE001 包结构异常时静默跳过图片
            pass

        if ocr_parts:
            text = (text + "\n\n" if text else "") + "\n\n".join(ocr_parts)
            # 图片文字无段落号，标注来源为图片
            segments.extend(
                {"text": ocr_text, "para": None}
                for ocr_text in ocr_parts
            )

        return LoadedDocument(
            text=text,
            metadata={
                "type": "docx",
                "embedded_images": image_count,
                "ocr_images": ocr_count,
            },
            segments=segments,
        )
