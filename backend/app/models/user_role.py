"""user_role —— 用户与角色关联表（多对多）。

为什么用关联表而不是在账号表加 role 字段：
一个用户可能同时是"编辑"和"某知识库管理员"，字段存不下多个角色；
关联表还能记录授权人、授权时间、到期时间，满足审计与临时授权需求。

查询要点：按 user_id 走 uk_user_role 复合索引即可拿到全部角色，
再 join role_permission 得到权限点集合，通常在登录时算一次并缓存。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserRole(Base):
    """用户-角色关联表：一行 = 一次授权。"""

    __tablename__ = "user_role"
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uk_user_role"),
        Index("idx_user_role_role", "role_id"),
        {"comment": "用户-角色关联表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="关联记录主键")
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联用户 ID；用户删除后授权自动清理",
    )
    role_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("role.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联角色 ID",
    )
    granted_by: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="SET NULL"),
        comment="授权操作人 ID，审计谁给谁授的权",
    )
    granted_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="授权时间"
    )
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="授权到期时间，支撑临时授权；NULL 表示永久有效"
    )
