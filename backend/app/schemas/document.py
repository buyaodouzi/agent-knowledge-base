"""app/schemas/document.py —— 文档出入参模型。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ext: str | None
    size: int | None
    status: str
    chunk_count: int
    owner_id: int
    uploader_name: str | None = None
    created_at: datetime
