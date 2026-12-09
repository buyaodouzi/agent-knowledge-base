"""test_multimodal_loader.py —— 4.4 多模态 loader（图片 OCR + pdf/docx 内嵌图片）单测。

覆盖 `ocr_image_bytes` 的 fail-open（空字节 / 无 key / HTTP 错误）与响应解析健壮性
（content 字符串 / reasoning_content 回退 / content 列表分段），以及 pdf / docx loader
的图片提取接线（monkeypatch OCR 避免真实网络）。
"""
from __future__ import annotations

import httpx

from app.rag.loader.image_loader import ImageLoader, ocr_image_bytes


def _fake_resp(message: dict):
    class _Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"choices": [{"message": message}]}

    return _Resp()


def test_ocr_empty_bytes_returns_empty():
    assert ocr_image_bytes(b"", "image/png") == ""


def test_ocr_no_key_returns_empty(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "")
    )
    assert ocr_image_bytes(b"abc", "image/png") == ""


def test_ocr_http_error_returns_empty(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "k")
    )

    def _raise(*a, **k):
        raise httpx.HTTPError("boom")

    monkeypatch.setattr("app.rag.loader.image_loader.httpx.post", _raise)
    assert ocr_image_bytes(b"abc", "image/png") == ""


def test_ocr_content_string(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "k")
    )
    monkeypatch.setattr(
        "app.rag.loader.image_loader.httpx.post",
        lambda *a, **k: _fake_resp({"content": " 识别结果 "}),
    )
    assert ocr_image_bytes(b"abc", "image/png") == "识别结果"


def test_ocr_fallback_reasoning_content(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "k")
    )
    monkeypatch.setattr(
        "app.rag.loader.image_loader.httpx.post",
        lambda *a, **k: _fake_resp({"reasoning_content": "推理文字"}),
    )
    assert ocr_image_bytes(b"abc", "image/png") == "推理文字"


def test_ocr_content_as_list(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "k")
    )
    monkeypatch.setattr(
        "app.rag.loader.image_loader.httpx.post",
        lambda *a, **k: _fake_resp(
            {"content": [{"type": "text", "text": "甲"}, {"type": "text", "text": "乙"}]}
        ),
    )
    assert ocr_image_bytes(b"abc", "image/png") == "甲乙"


def test_imageloader_no_key_skipped(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "")
    )
    doc = ImageLoader().load("/nonexistent.png")
    assert doc.metadata == {"type": "image", "ocr": "skipped_no_key"}
    assert doc.text == ""


def test_imageloader_missing_file_failed(monkeypatch):
    monkeypatch.setattr(
        "app.rag.loader.image_loader._vision_config", lambda: ("m", "http://x", "k")
    )
    doc = ImageLoader().load("/nonexistent.png")
    assert doc.metadata == {"type": "image", "ocr": "failed"}


def test_pdf_loader_blank_pdf_no_images(tmp_path, monkeypatch):
    from pypdf import PdfWriter

    from app.rag.loader.pdf_loader import PdfLoader

    monkeypatch.setattr("app.rag.loader.pdf_loader.ocr_image_bytes", lambda *a, **k: "")
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    p = tmp_path / "blank.pdf"
    with open(p, "wb") as f:
        w.write(f)
    doc = PdfLoader().load(str(p))
    assert doc.metadata["type"] == "pdf"
    assert doc.metadata["embedded_images"] == 0
    assert doc.metadata["ocr_images"] == 0


def test_docx_loader_extracts_text(tmp_path, monkeypatch):
    from docx import Document

    from app.rag.loader.docx_loader import DocxLoader

    monkeypatch.setattr("app.rag.loader.docx_loader.ocr_image_bytes", lambda *a, **k: "")
    d = Document()
    d.add_paragraph("hello world")
    p = tmp_path / "t.docx"
    d.save(str(p))
    doc = DocxLoader().load(str(p))
    assert "hello world" in doc.text
    assert doc.metadata["type"] == "docx"
    assert "embedded_images" in doc.metadata
    assert "ocr_images" in doc.metadata
