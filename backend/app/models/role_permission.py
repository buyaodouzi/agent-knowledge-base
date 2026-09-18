"""role_permission —— 角色与权限点关联表（多对多）。

它是 RBAC 的"骨架"：role 决定"这个角色有哪些动作权限"，
改权限配置只动这张表的数据，不用改代码、不用动表结构。

维护建议：内置角色（role.is_system=1）的授权由初始化脚本写入，
运营在界面上新增自定义角色时，只是往这张表插数据。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RolePermission(Base):
    """角色-权限关联表：一行 = 某角色拥有某权限点。"""

    __tablename__ = "role_permission"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uk_role_permission"),
        Index("idx_role_perm_permission", "permission_id"),
        {"comment": "角色-权限关联表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="关联记录主键")
    role_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("role.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联角色 ID；角色删除后授权自动清理",
    )
    permission_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("permission.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联权限点 ID",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="授权时间"
    )
