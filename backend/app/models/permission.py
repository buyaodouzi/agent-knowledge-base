"""permission —— 权限点表：系统里一个"可被授权的动作"就是一行。

为什么要有这张表：如果权限只写在代码里，管理员就无法自定义角色。
把权限点落成数据，才能做到"角色可配置、权限可审计"。

编码规范：`模块:动作`，如 document:upload、kb:delete、user:manage。
新增接口时同步往这里加一行，并在 role_permission 里挂给相应角色。
"""
from datetime import datetime

from sqlalchemy import DateTime, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Permission(Base):
    """权限点表：新增功能时只加数据，不改表结构。"""

    __tablename__ = "permission"
    __table_args__ = (
        UniqueConstraint("code", name="uk_permission_code"),
        Index("idx_permission_module", "module"),
        {"comment": "权限点表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="权限点主键")
    code: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="权限点编码，如 document:upload、kb:manage、user:manage"
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="权限名称：上传文档 / 管理知识库 / 管理用户")
    module: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="所属模块：document/kb/chat/user/agent/model"
    )
    action: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="动作类型：view/create/update/delete/manage"
    )
    description: Mapped[str | None] = mapped_column(String(255), comment="权限说明，写清能做什么，供配置界面展示")
    is_active: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="是否启用：1启用 0禁用"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
