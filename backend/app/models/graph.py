"""graph —— 知识图谱表：节点 + 边。

「规则抽取」：文档完成（ready）时按规则生成——
- 主题节点（topic）：按部门聚类，一个部门一个；
- 知识页节点（knowledge_page）：对应编译出的知识页；
- 来源文档节点（doc_source）：对应原始文档；
- 边：主题 → 知识页（包含）、知识页 → 来源文档（来源于）。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GraphNode(Base):
    """图谱节点表。"""

    __tablename__ = "graph_node"
    __table_args__ = (
        Index("idx_gnode_key", "node_key", unique=True),
        Index("idx_gnode_cluster", "cluster"),
        {"comment": "知识图谱节点表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="节点主键"
    )
    node_key: Mapped[str] = mapped_column(String(128), nullable=False, comment="业务唯一键，如 topic:研发 / page:12 / source:12")
    label: Mapped[str] = mapped_column(String(255), nullable=False, comment="节点展示名")
    node_type: Mapped[str] = mapped_column(
        String(16), nullable=False, comment="节点类型：topic/doc_source/knowledge_page"
    )
    cluster: Mapped[str | None] = mapped_column(String(64), comment="所属聚类（部门）")
    document_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("document.id", ondelete="CASCADE"),
        comment="关联文档 ID（知识页/来源节点）",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )


class GraphEdge(Base):
    """图谱边表。"""

    __tablename__ = "graph_edge"
    __table_args__ = (
        Index("idx_gedge_source", "source_key"),
        Index("idx_gedge_target", "target_key"),
        {"comment": "知识图谱边表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="边主键"
    )
    source_key: Mapped[str] = mapped_column(String(128), nullable=False, comment="起点节点键")
    target_key: Mapped[str] = mapped_column(String(128), nullable=False, comment="终点节点键")
    relation: Mapped[str | None] = mapped_column(String(64), comment="关系语义，如 包含/来源于")
    document_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("document.id", ondelete="CASCADE"),
        comment="证据溯源：该关系边由哪个文档抽取而来（concept 关系边/包含边）",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
