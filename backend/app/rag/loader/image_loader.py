"""app/rag/loader/image_loader.py —— 图片 OCR：识别图片中的文字。

用阿里云 DashScope 的 qwen-vl-ocr 多模态模型（OpenAI 兼容协议）把图片转成文本，
供知识库把「截图 / 扫描件 / 带字海报」等图片纳入可检索文档；同时提供
`ocr_image_bytes` 供 PDF / Word 解析器复用，识别文档内嵌图片。

- 输入：本地图片路径（png / jpg / jpeg / webp / bmp）；
- 输出：LoadedDocument（text 为识别出的文字，metadata 标注来源类型为 image）；
- fail-open：模型不可用 / 无 key / 网络异常时返回空文本（上层按空文档处理，
  不会因为 OCR 失败把整条索引流水线搞挂）。
"""
from __future__ import annotations

import base64
import mimetypes

import httpx

from app.core.config import settings
from app.rag.loader.base import BaseLoader, LoadedDocument

# 支持的图片扩展名（get_loader 按扩展名分发，这里只认这些）
IMAGE_EXTS = {"png", "jpg", "jpeg", "webp", "bmp"}

_OCR_PROMPT = "请提取图片中的所有文字内容。"


def _vision_config() -> tuple[str, str, str]:
    """返回 (model, base_url, api_key)。"""
    model = getattr(settings, "vision_model", "") or "qwen-vl-ocr"
    base_url = (
        getattr(settings, "vision_base_url", "")
        or "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ).rstrip("/")
    api_key = getattr(settings, "vision_api_key", "") or settings.embedding_api_key
    return model, base_url, api_key


def _data_url_from_bytes(image_bytes: bytes, mime: str) -> str:
    """把图片字节编码为 data URL（qwen-vl-ocr 支持 base64 图片输入）。"""
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return f"data:{mime};base64,{b64}"


def ocr_image_bytes(image_bytes: bytes, mime: str = "image/png") -> str:
    """对图片字节做 OCR（qwen-vl-ocr），返回识别文字；失败/无 key 返回空串（fail-open）。

    供 ImageLoader 与 pdf/docx 解析器复用：传入图片字节即可，无需落盘。
    """
    model, base_url, api_key = _vision_config()
    if not api_key or not image_bytes:
        return ""

    try:
        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {"url": _data_url_from_bytes(image_bytes, mime)},
                            },
                            {"type": "text", "text": _OCR_PROMPT},
                        ],
                    }
                ],
            },
            timeout=120.0,
        )
        resp.raise_for_status()
        data = resp.json()
        message = (data.get("choices") or [{}])[0].get("message") or {}
        content = message.get("content") or message.get("reasoning_content") or ""
        # 部分多模态模型把 content 返回为分段列表（[{type:text,text:...}, ...]），这里兜底拼接
        if isinstance(content, list):
            content = "".join(
                (p.get("text") if isinstance(p, dict) else str(p)) for p in content
            )
        return (content or "").strip()
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
        return ""


class ImageLoader(BaseLoader):
    """图片 OCR 解析器：调用 qwen-vl-ocr 提取图片内文字。"""

    def load(self, path: str) -> LoadedDocument:
        _, _, api_key = _vision_config()
        if not api_key:
            return LoadedDocument(text="", metadata={"type": "image", "ocr": "skipped_no_key"})

        try:
            with open(path, "rb") as f:
                image_bytes = f.read()
        except OSError:
            return LoadedDocument(text="", metadata={"type": "image", "ocr": "failed"})

        mime = mimetypes.guess_type(path)[0] or "image/png"
        text = ocr_image_bytes(image_bytes, mime)
        if not text:
            return LoadedDocument(text="", metadata={"type": "image", "ocr": "failed"})
        return LoadedDocument(text=text, metadata={"type": "image", "ocr": "ok"})


__all__ = ["ImageLoader", "IMAGE_EXTS", "ocr_image_bytes"]
