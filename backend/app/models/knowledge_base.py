"""knowledge_base —— 知识库表：数据权限的"对象"，也是文档与切片的归属容器。

为什么要独立成表：知识库是授权的最小单位。
不建这张表，就无法表达"张三只能用 A 库、李四能用 A 和 C 库"。

visibility 与 user_knowledge_base 的分工：
- visibility 决定"默认可见范围"（私有 / 指定用户 / 全部注册用户）；
- user_knowledge_base 决定"额外点名授权给谁、给他什么级别的权限"。
两者叠加才是最终可见性。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class KnowledgeBase(Base):
    """知识库表：一个库 = 一批文档 + 一套检索参数。"""

    __tablename__ = "knowledge_base"
    __table_args__ = (
        Index("idx_kb_owner", "owner_id"),
        Index("idx_kb_visibility", "visibility"),
        {"comment": "知识库表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="知识库主键")
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="知识库名称")
    description: Mapped[str | None] = mapped_column(String(512), comment="描述：这个库收录什么范围的资料")
    owner_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id"),
        nullable=False,
        comment="所有者 ID，拥有该库的管理权限",
    )
    visibility: Mapped[int] = mapped_column(
        TINYINT,
        nullable=False,
        server_default=text("0"),
        comment="默认可见性：0私有 1指定用户 2全部注册用户",
    )
    embedding_model: Mapped[str | None] = mapped_column(
        String(64), comment="本库使用的嵌入模型；更换模型必须重建索引，否则新旧向量不可比"
    )
    chunk_size: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("500"), comment="切片长度（字符数）"
    )
    chunk_overlap: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("50"), comment="切片重叠长度，防止答案被切断在边界"
    )
    doc_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="文档数缓存，避免列表页对每行做 count(*)"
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
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="软删除时间，NULL 表示未删除")
