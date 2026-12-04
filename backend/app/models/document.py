"""document —— 文档表：知识库里每一份原始文档的元数据与解析状态。

状态机（status 列）：pending → parsing → indexing → ready，任一步失败转 failed。
前端上传后轮询或订阅状态，就能显示"解析中 / 索引中 / 可用"。
error_msg 保留失败原因，用户不必翻服务端日志。

去重：UNIQUE(kb_id, file_hash)，同一知识库内相同内容只保留一份；
不同知识库允许存在同一份文件（隔离要求）。
"""
from datetime import datetime

from sqlalchemy import CHAR, BigInteger, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Document(Base):
    """文档表：一行一份文档，chunk 表通过 document_id 挂在其下。"""

    __tablename__ = "document"
    __table_args__ = (
        UniqueConstraint("kb_id", "file_hash", name="uk_doc_kb_hash"),
        Index("idx_doc_kb_status", "kb_id", "status"),
        Index("idx_doc_owner", "owner_id"),
        {"comment": "文档表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="文档主键")
    kb_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("knowledge_base.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属知识库 ID；库删除时文档一并清理",
    )
    owner_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id"),
        nullable=False,
        comment="上传者 ID：可写级别的用户只能删除自己上传的文档",
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="原始文件名，用于引用展示")
    ext: Mapped[str | None] = mapped_column(String(16), comment="扩展名：pdf/docx/md/txt，决定用哪个解析器")
    size: Mapped[int | None] = mapped_column(BigInteger, comment="文件字节数")
    file_hash: Mapped[str | None] = mapped_column(
        CHAR(64), comment="文件内容 SHA-256，配合 kb_id 实现同库去重"
    )
    storage_path: Mapped[str | None] = mapped_column(
        String(512), comment="相对 storage/uploads 的存储路径，便于整体搬迁"
    )
    source_type: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="来源：1本地上传 2网页抓取 3手工录入"
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default=text("'pending'"),
        comment="解析状态：pending/parsing/indexing/ready/failed",
    )
    error_msg: Mapped[str | None] = mapped_column(String(512), comment="失败原因，可直接展示给用户")
    chunk_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="切片数量，索引完成后回填"
    )
    page_count: Mapped[int | None] = mapped_column(Integer, comment="页数（PDF/Word），用于引用定位与进度展示")
    language: Mapped[str | None] = mapped_column(String(16), comment="语种：zh/en，影响分词与提示词选择")
    visibility: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="文档级可见性：0跟随知识库 1仅自己可见"
    )
    summary: Mapped[str | None] = mapped_column(
        String(512), comment="简介：自动生成或人工确认的摘要"
    )
    department: Mapped[str | None] = mapped_column(
        String(64), comment="所属部门：产品部/研发部/客服部/安全部/运维部/人力资源部"
    )
    permission_level: Mapped[str] = mapped_column(
        String(8),
        nullable=False,
        server_default=text("'L1'"),
        comment="权限等级：L0所有人可看 L1正式员工 L2部门经理或负责人 L3业务主管 L4总经理 L5董事长",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间（上传时间）"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，状态流转时自动刷新",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="软删除时间，NULL 表示未删除")
