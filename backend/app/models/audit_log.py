"""audit_log —— 高危操作审计日志表（容器管理等需要留痕的操作）。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = ({"comment": "高危操作审计日志表"},)

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    operator_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="SET NULL"),
        comment="操作管理员 ID",
    )
    action: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="操作类型（如 container.wake/sleep/restart/delete）"
    )
    target_user_id: Mapped[str | None] = mapped_column(
        String(64), comment="操作对象（容器组所属用户 ID）"
    )
    detail: Mapped[str | None] = mapped_column(
        String(512), comment="操作细节（如 delete_pvc 取值、结果摘要）"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="操作时间"
    )
