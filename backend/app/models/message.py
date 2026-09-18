"""message —— 消息表：会话里的每一条问答，含引用与成本数据。

content 用 MEDIUMTEXT：长文档摘要在 TEXT（64KB）下可能被截断，MEDIUMTEXT 上限 16MB 更安全。
citations 用 JSON 而不是拆引用表：引用片段是随答案一次性生成、只读展示的从属数据，
拆表只会增加 join；结构为 [{doc_id, doc_name, page, chunk_id, snippet}]。
token 与 latency 列用于成本核算与性能定位，是后期调优的数据基础。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, text
from sqlalchemy.dialects.mysql import BIGINT, MEDIUMTEXT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Message(Base):
    """消息表：一行一问或一答，按 session_id + id 顺序即对话时间线。"""

    __tablename__ = "message"
    __table_args__ = (
        Index("idx_msg_session", "session_id", "id"),
        Index("idx_msg_user", "user_id", "created_at"),
        {"comment": "对话消息表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="消息主键")
    session_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("chat_session.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属会话 ID；会话删除时消息一并清理",
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="归属用户 ID（冗余），让用户维度的统计免于 join 会话表",
    )
    role: Mapped[str] = mapped_column(
        String(16), nullable=False, comment="角色：user提问 / assistant回答 / system系统 / tool工具返回"
    )
    content: Mapped[str] = mapped_column(MEDIUMTEXT, nullable=False, comment="消息正文")
    citations: Mapped[list | None] = mapped_column(
        JSON, comment="引用数组：文档ID、文档名、页码、切片ID、原文片段，用于前端渲染引用卡片"
    )
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, comment="提示词 token 数，用于成本核算")
    completion_tokens: Mapped[int | None] = mapped_column(Integer, comment="生成 token 数，用于成本核算")
    total_tokens: Mapped[int | None] = mapped_column(Integer, comment="合计 token 数")
    latency_ms: Mapped[int | None] = mapped_column(Integer, comment="端到端耗时毫秒，用于性能定位")
    model: Mapped[str | None] = mapped_column(String(64), comment="实际响应的模型名，追溯答案来源")
    status: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="状态：1完成 2生成中 3失败 4用户中止"
    )
    error_msg: Mapped[str | None] = mapped_column(String(512), comment="失败原因")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
