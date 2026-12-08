"""app/rag/loader/image_loader.py —— 图片解析器：OCR 识别图片中的文字。

用阿里云 DashScope 的 qwen-vl-ocr 多模态模型（OpenAI 兼容协议）把图片转成文本，
供知识库把「截图 / 扫描件 / 带字海报」等图片纳入可检索文档。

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


def _data_url(path: str) -> str:
    """读文件并编码为 data URL（qwen-vl-ocr 支持 base64 图片输入）。"""
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


class ImageLoader(BaseLoader):
    """图片 OCR 解析器：调用 qwen-vl-ocr 提取图片内文字。"""

    def load(self, path: str) -> LoadedDocument:
        model = getattr(settings, "vision_model", "") or "qwen-vl-ocr"
        base_url = (
            getattr(settings, "vision_base_url", "")
            or "https://dashscope.aliyuncs.com/compatible-mode/v1"
        ).rstrip("/")
        api_key = getattr(settings, "vision_api_key", "") or settings.embedding_api_key

        if not api_key:
            return LoadedDocument(text="", metadata={"type": "image", "ocr": "skipped_no_key"})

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
                                    "image_url": {"url": _data_url(path)},
                                },
                                {
                                    "type": "text",
                                    "text": "请识别并完整提取图片中的全部文字，保留原有顺序与段落结构，只输出文字内容，不要解释。",
                                },
                            ],
                        }
                    ],
                },
                timeout=120.0,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"] or ""
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            return LoadedDocument(text="", metadata={"type": "image", "ocr": "failed"})

        return LoadedDocument(text=text.strip(), metadata={"type": "image", "ocr": "ok"})


__all__ = ["ImageLoader", "IMAGE_EXTS"]
