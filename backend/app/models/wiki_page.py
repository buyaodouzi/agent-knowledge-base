"""wiki_page —— Wiki 知识页表：把文档编译成可读、可互链、可追溯的知识页面。

「从文档自动编译」：文档处理完成（ready）时，由编译钩子生成/更新一条知识页，
标题=资料名、简介=文档简介、要点=前几段切片、来源=该文档。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, text
from sqlalchemy.dialects.mysql import BIGINT, MEDIUMTEXT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WikiPage(Base):
    """Wiki 知识页表：一行一篇编译好的知识页面。"""

    __tablename__ = "wiki_page"
    __table_args__ = (
        Index("idx_wiki_dept", "department"),
        Index("idx_wiki_type", "page_type"),
        Index("idx_wiki_source_doc", "source_document_id"),
        {"comment": "Wiki 知识页表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="知识页主键"
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, comment="知识页标题")
    summary: Mapped[str | None] = mapped_column(String(512), comment="一句话简介")
    generated_by: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'rule'"),
        comment="生成方式：rule规则拼接 / llm大模型编译",
    )
    page_type: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'概念'"), comment="页面类型：概念/系统/手册/策略"
    )
    department: Mapped[str | None] = mapped_column(String(64), comment="所属主题/部门")
    source_document_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("document.id", ondelete="SET NULL"),
        comment="来源文档 ID；文档删除后知识页保留、来源置空",
    )
    key_points: Mapped[list | None] = mapped_column(JSON, comment="知识要点列表")
    content: Mapped[str | None] = mapped_column(MEDIUMTEXT, comment="正文")
    source_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="来源引用数"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间",
    )
