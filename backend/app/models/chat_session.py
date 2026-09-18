"""chat_session —— 会话表（原草案名为 session，这里改名避免与关键字和框架概念混淆）。

一行 = 一次对话线程，用户侧的"会话列表"就是按 user_id 查这张表。
kb_id 允许为空：不指定知识库时走"通用问答"，指定时把检索范围限定在某个库内。

msg_count 是缓存列：会话列表要显示消息条数，没这列就得对 message 表逐行 count。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChatSession(Base):
    """会话表：一个用户、一个知识库、一条时间线。"""

    __tablename__ = "chat_session"
    __table_args__ = (
        Index("idx_session_user_time", "user_id", "updated_at"),
        Index("idx_session_kb", "kb_id"),
        {"comment": "对话会话表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="会话主键")
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="会话归属用户，用户只能看到自己的会话；一对多用外键列而非关联表",
    )
    kb_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("knowledge_base.id", ondelete="SET NULL"),
        comment="限定检索的知识库 ID；为空表示通用问答，不限定范围",
    )
    title: Mapped[str | None] = mapped_column(
        String(128), comment="会话标题，首轮提问后由模型或截断规则自动生成"
    )
    msg_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="消息数缓存，避免列表页逐行统计"
    )
    model: Mapped[str | None] = mapped_column(
        String(64), comment="本会话使用的对话模型，便于回溯答案由哪个模型生成"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="最后活跃时间，会话列表按此倒序",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="软删除时间，NULL 表示未删除")
