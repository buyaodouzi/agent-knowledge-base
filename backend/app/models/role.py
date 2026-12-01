"""role —— 角色表：权限的载体。

权限判定链路：用户 → user_role → role → role_permission → permission（能做什么动作）
              再叠加 user_knowledge_base → 能碰哪些知识库（数据权限）。

约定：代码里判断权限一律用 code（如 "sys_admin"），绝不用 name，避免改显示名就把逻辑改坏。
"""
from datetime import datetime

from sqlalchemy import DateTime, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Role(Base):
    """角色表：内置角色（is_system=1）不允许删除或改名。"""

    __tablename__ = "role"
    __table_args__ = (
        UniqueConstraint("code", name="uk_role_code"),
        Index("idx_role_scope", "scope"),
        {"comment": "角色表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="角色主键")
    code: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="角色编码：registered/editor/kb_admin/sys_admin，代码按编码判断"
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="角色显示名：注册用户/编辑/知识库管理员/系统管理员")
    scope: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="作用域：0全局角色 1知识库内角色"
    )
    description: Mapped[str | None] = mapped_column(String(255), comment="角色职责说明")
    is_system: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否内置角色：1不允许删除改名"
    )
    is_active: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="是否启用：1启用 0禁用"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新",
    )
