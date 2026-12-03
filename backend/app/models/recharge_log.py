"""recharge_log —— 积分充值记录表：金额 → 积分（1元=100积分）。"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RechargeLog(Base):
    __tablename__ = "recharge_log"
    __table_args__ = ({"comment": "积分充值记录表"},)

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="用户 ID",
    )
    amount_yuan: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, comment="充值金额（元）"
    )
    points: Mapped[Decimal] = mapped_column(
        Numeric(14, 4), nullable=False, comment="到账积分"
    )
    operator_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), comment="操作管理员 ID"
    )
    status: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="状态：1成功 2退款"
    )
    remark: Mapped[str | None] = mapped_column(String(255), comment="备注")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="充值时间"
    )
