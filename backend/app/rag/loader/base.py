"""app/rag/loader/base.py —— 文档解析器抽象基类。

统一输出 LoadedDocument（文本 + 元数据），上层只依赖本接口，
换解析器（PDF / Word / 文本 / 未来 OCR）不影响业务代码。
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class LoadedDocument:
    """解析结果：纯文本 + 元数据（类型、页数等）+ 分段（逐页/逐段，用于引用溯源）。"""

    text: str
    metadata: dict = field(default_factory=dict)
    segments: list[dict] | None = None  # [{"text": str, "page"?: int, "para"?: int}]


class BaseLoader(ABC):
    """解析器统一接口。"""

    @abstractmethod
    def load(self, path: str) -> LoadedDocument:
        """从文件路径解析出文本与元数据。"""
