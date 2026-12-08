"""trace_span —— 链路追踪 span 表：一次请求/一轮对话里每个环节的耗时与元数据。

监控中心「链路追踪 / 总览 / 指标监控」三个子功能的数据源。AI-Platform 在每次
请求中埋点上报结构化 span（请求根 span、LLM 调用、工具调用……），用 trace_id
把它们串成一条完整调用链，用 parent_span_id 表达父子嵌套关系。

与 agent_run / retrieval_log 的分工：那两张是「业务事件表」（一次 Agent 运行、
一次检索的完整快照）；trace_span 是「通用可观测性表」，任何服务、任何环节都能
上报，不绑定业务语义。kind 字段区分 span 类型（request/llm/tool/retrieval/internal）。

存储策略：只增不改、增长快，建议按天归档或只保留近 7~30 天。
"""
from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, JSON, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TraceSpan(Base):
    """链路追踪 span：一行一个调用环节。"""

    __tablename__ = "trace_span"
    __table_args__ = (
        Index("idx_span_trace", "trace_id"),
        Index("idx_span_user_time", "user_id", "created_at"),
        Index("idx_span_conv_time", "conversation_id", "created_at"),
        {"comment": "链路追踪 span 表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    trace_id: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="一次请求/一轮对话的全局追踪 ID，串联所有 span"
    )
    span_id: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="当前 span 的唯一 ID"
    )
    parent_span_id: Mapped[str | None] = mapped_column(
        String(64), comment="父 span ID；根 span 为空"
    )
    service: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'ai-platform'"), comment="来源服务"
    )
    name: Mapped[str] = mapped_column(
        String(128), nullable=False, comment="span 名称，如 chat / llm.call / tool.call"
    )
    kind: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default=text("'internal'"),
        comment="span 类型：request / llm / tool / retrieval / internal",
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'ok'"), comment="ok / error"
    )
    start_time: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="span 开始时间（客户端上报）"
    )
    duration_ms: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="耗时毫秒"
    )
    user_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), comment="用户 ID；跨系统冗余，无外键约束"
    )
    username: Mapped[str | None] = mapped_column(String(64), comment="用户名（冗余，便于展示）")
    conversation_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), comment="会话 ID；AI-Platform 本地 SQLite 的会话 ID，无外键约束"
    )
    model: Mapped[str | None] = mapped_column(String(128), comment="LLM 模型名（llm 类 span 才有）")
    prompt_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="输入 token"
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="输出 token"
    )
    attributes: Mapped[dict | None] = mapped_column(
        JSON, comment="额外结构化字段（错误信息、工具入参摘要等）"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="入库时间"
    )
