"""test_loader_segments.py —— ⑥ 引用溯源：loader 输出 segments（页/段）。"""
from __future__ import annotations

from app.rag.loader.docx_loader import DocxLoader
from app.rag.loader.pdf_loader import PdfLoader


def _build_pdf(path, page_texts):
    """构造一个极简多页 PDF（Helvetica 文本，ASCII），供 pypdf 提取。"""
    objs = []
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{3 + i*2} 0 R" for i in range(len(page_texts)))
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_texts)} >>".encode())
    font_num = 3 + len(page_texts) * 2
    for i, t in enumerate(page_texts):
        page_num = 3 + i * 2
        cont_num = 4 + i * 2
        objs.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_num} 0 R >> >> /Contents {cont_num} 0 R >>".encode()
        )
        stream = f"BT /F1 14 Tf 72 720 Td ({t}) Tj ET".encode()
        objs.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    n = len(objs)
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0] * (n + 1)
    for i, obj in enumerate(objs, start=1):
        offsets[i] = len(out)
        out += str(i).encode() + b" 0 obj\n" + obj + b"\nendobj\n"
    xref_pos = len(out)
    out += f"xref\n0 {n+1}\n".encode()
    out += b"0000000000 65535 f \n"
    for i in range(1, n + 1):
        out += f"{offsets[i]:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {n+1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    with open(path, "wb") as f:
        f.write(out)


def test_pdf_segments(tmp_path):
    p = tmp_path / "t.pdf"
    _build_pdf(str(p), ["First page content", "Second page content"])
    loaded = PdfLoader().load(str(p))
    assert loaded.segments is not None
    assert [s["page"] for s in loaded.segments] == [1, 2]
    assert "First page" in loaded.segments[0]["text"]
    assert "Second page" in loaded.segments[1]["text"]


def test_docx_segments(tmp_path):
    from docx import Document as DocxDocument

    p = tmp_path / "t.docx"
    d = DocxDocument()
    for t in ["第一段", "第二段", "第三段"]:
        d.add_paragraph(t)
    d.save(str(p))

    loaded = DocxLoader().load(str(p))
    assert loaded.segments is not None
    assert [s["para"] for s in loaded.segments] == [1, 2, 3]
    assert [s["text"] for s in loaded.segments] == ["第一段", "第二段", "第三段"]


def test_docx_skips_thumbnail(tmp_path):
    """默认 docx 模板含 /docProps/thumbnail.jpeg，但非 /word/media/ 正文图片应被跳过。"""
    from docx import Document as DocxDocument

    p = tmp_path / "t2.docx"
    d = DocxDocument()
    d.add_paragraph("正文内容")
    d.save(str(p))

    loaded = DocxLoader().load(str(p))
    assert loaded.metadata.get("embedded_images", 0) == 0
    assert loaded.metadata.get("ocr_images", 0) == 0
    assert loaded.segments is not None
    assert all(s.get("para") is not None for s in loaded.segments)
