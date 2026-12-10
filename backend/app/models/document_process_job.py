"""document_process_job —— 文档处理任务表：异步分阶段流水线的状态机。

一条任务记录一份文档的 6 阶段处理进度（文件接收 → 内容解析 → 数据处理 →
文本分段 → 知识入库 → 处理完成），前端轮询本表展示真实阶段进度。

「数据处理」阶段需要人工确认元数据（简介/所属部门/权限），所以状态机里
status=waiting_input 表示暂停等待；用户提交元数据后，后续阶段才继续。
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT, MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DocumentProcessJob(Base):
    """文档处理任务表：一行一份文档的异步处理进度。"""

    __tablename__ = "document_process_job"
    __table_args__ = (
        Index("idx_dpj_document", "document_id"),
        {"comment": "文档处理任务表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="任务主键"
    )
    document_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("document.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属文档 ID",
    )
    current_stage: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'upload'"),
        comment="当前阶段：upload/parse/data/segment/index/complete",
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'running'"),
        comment="任务状态：running运行中 waiting_input等待人工确认 done完成 failed失败",
    )
    progress: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="整体进度 0-100"
    )
    extracted_text: Mapped[str | None] = mapped_column(
        MEDIUMTEXT, comment="内容解析后的纯文本，供文本分段阶段使用"
    )
    extracted_meta: Mapped[dict | None] = mapped_column(
        JSON, comment="解析出的分段元数据（页/段落），供引用溯源定位到具体页/段"
    )
    error_msg: Mapped[str | None] = mapped_column(String(512), comment="失败原因")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间",
    )
