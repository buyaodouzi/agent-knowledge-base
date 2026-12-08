"""app/schemas/document.py —— 文档出入参模型。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kb_id: int = 0
    name: str
    ext: str | None
    size: int | None
    status: str
    chunk_count: int
    summary: str | None = None
    department: str | None = None
    permission_level: str = "L1"
    owner_id: int
    uploader_name: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentMetadataSubmit(BaseModel):
    """「数据处理」阶段提交的元数据。

    summary 可为空：留空时由「LLM 自动编译 Wiki」在索引完成阶段生成简介。
    """

    summary: str = ""
    department: str
    permission_level: str


class ProcessStageOut(BaseModel):
    """单个处理阶段的状态。"""

    key: str
    label: str
    status: str  # done / running / waiting_input / pending / failed


class DocumentProcessingOut(BaseModel):
    """文档处理任务实时快照。"""

    document_id: int
    status: str  # running / waiting_input / done / failed
    current_stage: str
    progress: int
    error_msg: str | None = None
    doc_status: str
    stages: list[ProcessStageOut]
