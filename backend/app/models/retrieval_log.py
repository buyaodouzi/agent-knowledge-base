"""retrieval_log —— 检索日志表：每次检索的完整快照。

为什么 MVP 阶段就要有这张表：知识库效果差，90% 的排查动作都发生在这里 ——
"用户问了什么（query）→ 改写成了什么（rewritten_query）→ 召回了几条、分数多少
（hit_chunk_ids / scores）→ 有没有重排（rerank_used）→ 花了多久（latency_ms）"。
缺了它，你只能靠猜"是不是切片粒度不对"。

存储策略：这张表只增不改、增长快，建议按月归档或只保留近 90 天。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, Text, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RetrievalLog(Base):
    """检索日志表：一行一次检索，用于回答"为什么没检索到"和"为什么答错了"。"""

    __tablename__ = "retrieval_log"
    __table_args__ = (
        Index("idx_retrieval_kb_time", "kb_id", "created_at"),
        Index("idx_retrieval_session", "session_id"),
        {"comment": "检索日志表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    session_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("chat_session.id", ondelete="SET NULL"),
        comment="所属会话 ID；会话删除后日志保留，用于长期效果分析",
    )
    message_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("message.id", ondelete="SET NULL"),
        comment="对应的回答消息 ID，便于从一条差评反查当时的检索结果",
    )
    user_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="SET NULL"),
        comment="发起检索的用户 ID，用于按用户维度分析提问质量",
    )
    kb_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("knowledge_base.id", ondelete="SET NULL"),
        comment="检索范围限定的知识库 ID；为空表示未限定",
    )
    query: Mapped[str] = mapped_column(Text, nullable=False, comment="用户原始问题，原样记录便于复现")
    rewritten_query: Mapped[str | None] = mapped_column(
        Text, comment="多轮改写后真正用于检索的语句；调优时必须能看到它，否则无法解释召回偏差"
    )
    top_k: Mapped[int | None] = mapped_column(Integer, comment="本次设置的召回数量")
    hit_chunk_ids: Mapped[list | None] = mapped_column(
        JSON, comment="命中的切片 ID 列表，按相似度倒序"
    )
    scores: Mapped[list | None] = mapped_column(JSON, comment="与 hit_chunk_ids 对应的相似度分数")
    rerank_used: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否经过重排：0否 1是，用于评估重排收益"
    )
    latency_ms: Mapped[int | None] = mapped_column(Integer, comment="检索耗时毫秒，用于判断是否需要加缓存")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="检索时间"
    )
