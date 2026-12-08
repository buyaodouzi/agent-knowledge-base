"""trace_log —— 结构化日志表：监控中心「日志查询」子功能的数据源。

与 span 的分工：span 记「一次调用环节的耗时与元数据」，log 记「一条带级别的
事件消息」（如工具调用失败、额度不足、重试告警）。两者都用 trace_id 关联到同
一条调用链，日志查询页可以顺着 trace_id 从一条 error 日志下钻到完整链路。

存储策略：只增不改、增长快，建议按天归档或只保留近 7~30 天。
"""
from datetime import datetime

from sqlalchemy import DateTime, Index, JSON, String, Text, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TraceLog(Base):
    """结构化日志：一行一条带级别的事件消息。"""

    __tablename__ = "trace_log"
    __table_args__ = (
        Index("idx_log_trace", "trace_id"),
        Index("idx_log_service_time", "service", "created_at"),
        {"comment": "结构化日志表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    trace_id: Mapped[str | None] = mapped_column(
        String(64), comment="关联的追踪 ID，可下钻到链路"
    )
    service: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'ai-platform'"), comment="来源服务"
    )
    level: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'info'"),
        comment="日志级别：debug / info / warn / error",
    )
    message: Mapped[str] = mapped_column(Text, nullable=False, comment="日志内容")
    attributes: Mapped[dict | None] = mapped_column(
        JSON, comment="额外结构化字段（如工具名、重试次数等）"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="记录时间"
    )
