"""llm_usage_log —— LLM 用量明细表：记录每次调用消耗的 token（按用户、按模型）。"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LlmUsageLog(Base):
    __tablename__ = "llm_usage_log"
    __table_args__ = (
        Index("idx_usage_user_time", "user_id", "created_at"),
        Index("idx_usage_model_time", "llm_provider_id", "created_at"),
        {"comment": "LLM 用量明细表"},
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
    prompt_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="输入 token"
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="输出 token"
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="合计 token"
    )
    points: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 4), comment="本次消耗积分"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="记录时间"
    )
