"""user_quota —— 用户 LLM 额度表：每个用户一行额度（总额度/已用/启停）。"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Numeric, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserQuota(Base):
    __tablename__ = "user_quota"
    __table_args__ = (
        UniqueConstraint("user_id", name="uk_user_quota"),
        {"comment": "用户 LLM 额度表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        nullable=False,
        comment="用户 ID，关联 user_login.id（唯一）",
    )
    quota_tokens: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), nullable=False, server_default=text("0"), comment="总额度 token"
    )
    used_tokens: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), nullable=False, server_default=text("0"), comment="已用 token（弃用）"
    )
    quota_points: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 4), comment="积分总额度（1元=100积分）"
    )
    used_points: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 4), server_default=text("0"), comment="已用积分"
    )
    enabled: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="是否启用：0停用 1启用"
    )
    remark: Mapped[str | None] = mapped_column(String(255), comment="备注")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间",
    )
