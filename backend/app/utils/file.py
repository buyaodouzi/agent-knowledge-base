"""app/utils/file.py —— 文件工具：保存上传、类型与大小校验、内容哈希、路径处理。

职责边界（只做机械工作，不碰数据库、不碰解析）：
    字节流 → 校验 → 落盘 → 返回元信息（哈希 / 大小 / 相对路径 / 绝对路径）

调用方（后续 app/services/document_service.py）拿到 SavedFile 之后：
    1) 用 file_hash 配合 kb_id 查重（对应 document 表的 uk_doc_kb_hash 唯一键）
    2) 落 document 行，把 storage_path 等字段写进去
    3) 触发解析 → 切片 → 向量化

路径约定：上传原文统一落在 ``{storage}/uploads/年/月/日/`` 下，
文件名以内容哈希前 8 位作前缀 —— 同名不同内容不会互相覆盖，同内容天然落到同一路径。

安全说明：``filename`` 完全由客户端控制，因此落盘前必须清洗（去目录成分 + 过滤非法字符），
否则会出现 ``../`` 路径穿越或 Windows 保留字符导致写入失败。
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.core.config import settings

# 允许上传的扩展名（与 models/document.py 的 ext 字段注释一致：pdf/docx/md/txt）
ALLOWED_EXTS: frozenset[str] = frozenset({"pdf", "docx", "md", "txt"})

# 文件名中不允许出现的字符：Windows 保留字符 + 路径分隔符 + 控制字符；中文与空格保留
_ILLEGAL_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')

_MAX_NAME_LEN = 120  # 文件名长度上限，避免超出 Windows 路径长度限制
_HASH_CHUNK = 1024 * 1024  # 分块计算哈希时的块大小（1MB）
_UPLOAD_SUBDIR = "uploads"


class FileValidationError(ValueError):
    """上传文件校验失败。

    接口层（api/v1/documents.py）捕获后转成统一错误响应，
    例如 ``{"code": 40001, "data": null, "message": "文件类型不支持"}``。
    """


@dataclass(frozen=True)
class SavedFile:
    """一次成功落盘的结果，字段与 document 表逐一对应。"""

    original_name: str  # 清洗后的文件名（存 document.name，用于引用展示）
    ext: str  # 小写扩展名（存 document.ext，决定用哪个解析器）
    size: int  # 字节数（存 document.size）
    file_hash: str  # SHA-256 十六进制（存 document.file_hash，配合 kb_id 去重）
    storage_path: str  # 相对 storage 的路径（存 document.storage_path）
    abs_path: Path  # 绝对路径（交给解析器直接读，不入库）


# ==================== 校验 ====================


def get_ext(filename: str) -> str:
    """取小写扩展名（不含点）；无扩展名返回空串。"""
    return Path(filename).suffix.lstrip(".").lower()


def sanitize_filename(filename: str) -> str:
    """清洗文件名：只保留最后一段，并过滤非法字符。

    >>> sanitize_filename('../../etc/passwd')
    'passwd'
    >>> sanitize_filename('产品 手册 v2.pdf')
    '产品 手册 v2.pdf'
    """
    # 先把反斜杠统一成正斜杠：Windows 客户端可能传 "a\\b.pdf"，Path 在 POSIX 下不认反斜杠
    name = Path(filename.replace("\\", "/")).name
    name = _ILLEGAL_CHARS.sub("_", name).strip().strip(".")
    if len(name) > _MAX_NAME_LEN:
        stem, dot, ext = name.rpartition(".")
        name = f"{stem[: _MAX_NAME_LEN - len(ext) - 1]}{dot}{ext}" if dot else name[:_MAX_NAME_LEN]
    return name or "unnamed"


def format_size(size: int) -> str:
    """把字节数转成可读文本，仅用于错误提示。"""
    if size < 1024:
        return f"{size} B"
    value = size / 1024
    for unit in ("KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def validate_upload(filename: str, size: int) -> str:
    """校验扩展名与大小；通过则返回小写扩展名，否则抛 FileValidationError。"""
    ext = get_ext(filename)
    if not ext:
        raise FileValidationError("文件缺少扩展名，仅支持 pdf / docx / md / txt")
    if ext not in ALLOWED_EXTS:
        allowed = " / ".join(sorted(ALLOWED_EXTS))
        raise FileValidationError(f"文件类型不支持：.{ext}，仅支持 {allowed}")

    if size <= 0:
        raise FileValidationError("文件内容为空")
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if size > max_bytes:
        raise FileValidationError(
            f"文件过大（{format_size(size)}），上限 {settings.max_upload_mb} MB"
        )
    return ext


# ==================== 哈希 ====================


def compute_hash(data: bytes | bytearray) -> str:
    """计算内容 SHA-256，返回 64 位十六进制串（对应 document.file_hash CHAR(64)）。"""
    return hashlib.sha256(data).hexdigest()


def compute_hash_of_file(path: Path) -> str:
    """分块计算文件 SHA-256 —— 大文件不必一次性读进内存。"""
    digest = hashlib.sha256()
    with Path(path).open("rb") as fp:
        for block in iter(lambda: fp.read(_HASH_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


# ==================== 落盘 ====================


def build_upload_dir(now: datetime | None = None) -> Path:
    """按 ``uploads/年/月/日/`` 组织目录（不存在则创建），避免单目录文件过多。"""
    stamp = now or datetime.now()
    directory = settings.storage_path / _UPLOAD_SUBDIR / f"{stamp:%Y}" / f"{stamp:%m}" / f"{stamp:%d}"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _atomic_write(target: Path, data: bytes) -> None:
    """先写 .part 临时文件再原子替换。

    避免中途失败（磁盘满 / 进程被杀）留下半截文件，被后续解析当成完整文档。
    """
    tmp = target.with_name(target.name + ".part")
    try:
        tmp.write_bytes(data)
        tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)


def save_upload(data: bytes, filename: str) -> SavedFile:
    """校验 → 计算哈希 → 落盘，返回 SavedFile。

    Raises:
        FileValidationError: 扩展名或大小不合法（属于用户输入错误，接口层返回 4xx）。
        OSError: 写盘失败（磁盘满 / 无权限，属于服务端错误，接口层返回 5xx）。
    """
    size = len(data)
    ext = validate_upload(filename, size)
    file_hash = compute_hash(data)

    safe_name = sanitize_filename(filename)
    target = build_upload_dir() / f"{file_hash[:8]}_{safe_name}"
    _atomic_write(target, data)

    return SavedFile(
        original_name=safe_name,
        ext=ext,
        size=size,
        file_hash=file_hash,
        storage_path=target.relative_to(settings.storage_path).as_posix(),
        abs_path=target,
    )


def resolve_storage_path(storage_path: str) -> Path:
    """把库里存的相对路径还原成绝对路径（解析器读取原文时用）。

    带越界校验：即使 storage_path 被污染成 ``../../x``，也不会跑到 storage 目录外。
    """
    root = settings.storage_path.resolve()
    resolved = (root / storage_path).resolve()
    if not resolved.is_relative_to(root):
        raise FileValidationError(f"非法的存储路径：{storage_path}")
    return resolved


def delete_stored_file(storage_path: str) -> bool:
    """删除已落盘的原文；文件不存在返回 False（幂等，删除文档时可安全调用）。"""
    target = resolve_storage_path(storage_path)
    if not target.is_file():
        return False
    target.unlink()
    return True
