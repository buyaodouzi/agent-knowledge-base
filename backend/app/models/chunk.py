"""chunk —— 切片表：文档切分后的最小检索单元，知识库的核心数据。

检索时命中的就是这一行行记录，而不是整篇文档；命中的切片连同 meta 里的页码
一起返回给前端，就构成了"答案 + 引用出处"。

冗余 kb_id 的原因：向量检索常按知识库过滤，若只留 document_id 每次都要 join 文档表，
在检索热路径上是明显开销，属于有意的反范式。

embedding 列：用独立向量库（FAISS/Qdrant）时此列留空，向量存库外；
用 MySQL 小规模方案时写入 float32 二进制。
"""
from datetime import datetime

from sqlalchemy import CHAR, DateTime, ForeignKey, Index, Integer, JSON, LargeBinary, String, Text, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Chunk(Base):
    """切片表：一行一段文本，是喂给大模型的原料。"""

    __tablename__ = "chunk"
    __table_args__ = (
        Index("idx_chunk_document", "document_id", "seq"),
        Index("idx_chunk_kb", "kb_id"),
        Index("idx_chunk_content_hash", "content_hash"),
        {"comment": "文档切片表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="切片主键")
    document_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("document.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属文档 ID；文档删除时切片一并清理",
    )
    kb_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID（冗余字段），让按库检索免于 join 文档表",
    )
    seq: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="切片在文档内的顺序号，用于取前后文扩展上下文"
    )
    chunk_type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'child'"),
        comment="切片类型：parent=上下文父块（不索引）/ child=检索小块（进向量库）",
    )
    parent_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        nullable=True,
        comment="父块 ID（父文档检索：child 指向所属 parent；parent 自身与旧数据为 NULL）",
    )
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="切片正文，检索命中后直接进提示词")
    content_hash: Mapped[str | None] = mapped_column(
        CHAR(64), comment="切片内容 SHA-256，支撑增量更新：内容没变就跳过重新向量化"
    )
    token_count: Mapped[int | None] = mapped_column(
        Integer, comment="token 数，拼提示词时用于控制总预算，避免超模型上下文"
    )
    embedding: Mapped[bytes | None] = mapped_column(
        LargeBinary, comment="向量（float32 二进制）；改用独立向量库时此列为空"
    )
    embedding_dim: Mapped[int | None] = mapped_column(Integer, comment="向量维度，换嵌入模型后据此识别需要重建的切片")
    meta: Mapped[dict | None] = mapped_column(
        JSON, comment="元数据：页码、标题层级、字符偏移，用于引用定位与上下文拼接"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
