"""user_model —— 用户已分配模型表：用户 → llm_provider 模型（多对多）。

每个用户在模型管理里被分配了哪些可用的 LLM，落在这里；
助手平台将来据此决定该用户能用哪些模型。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserModel(Base):
    __tablename__ = "user_model"
    __table_args__ = (
        UniqueConstraint("user_id", "llm_provider_id", name="uk_user_model"),
        {"comment": "用户已分配模型表"},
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
    llm_provider_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("llm_provider.id", ondelete="CASCADE"),
        nullable=False,
        comment="模型 ID，关联 llm_provider.id",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
