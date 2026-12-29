"""user_agent —— 用户已分配 Agent 表：用户 → agent（多对多）。

每个用户被分配了哪些可用 Agent，落在这里；
助手平台据此决定该用户在「智能体」模式下能选择哪些 Agent。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserAgent(Base):
    __tablename__ = "user_agent"
    __table_args__ = (
        UniqueConstraint("user_id", "agent_id", name="uk_user_agent"),
        {"comment": "用户已分配 Agent 表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="用户 ID，关联 user_login.id",
    )
    agent_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("agent.id", ondelete="CASCADE"),
        nullable=False,
        comment="Agent ID，关联 agent.id",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
