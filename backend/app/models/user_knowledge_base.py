"""user_knowledge_base —— 用户与知识库授权关联表（数据权限）。

与 user_role 的区别（两层权限必须叠加才完整）：
- user_role / role_permission 管"能做什么动作"（上传、删除、管理用户）；
- 本表管"能碰哪些数据"（哪些知识库、在库里是什么级别）。

perm_level 三级已足够覆盖 MVP，避免一上来就做字段级数据权限：
1 只读 —— 只能提问、看引用；
2 可写 —— 还能上传与删除自己上传的文档；
3 管理 —— 还能改库设置、删库、授权他人。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserKnowledgeBase(Base):
    """用户-知识库授权关联表：一行 = 把某个库按某个级别授权给某个用户。"""

    __tablename__ = "user_knowledge_base"
    __table_args__ = (
        UniqueConstraint("user_id", "kb_id", name="uk_user_kb"),
        Index("idx_ukb_kb", "kb_id"),
        {"comment": "用户-知识库授权关联表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="关联记录主键")
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="被授权用户 ID；用户删除后授权自动清理",
    )
    kb_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="被授权知识库 ID；知识库删除后授权自动清理",
    )
    perm_level: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="库内权限：1只读 2可写 3管理"
    )
    granted_by: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="SET NULL"),
        comment="授权操作人 ID，审计用",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="授权时间"
    )
