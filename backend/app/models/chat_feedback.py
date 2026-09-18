"""chat_feedback —— 答案反馈表：用户对回答的点赞点踩与原因。

这是知识库项目最有价值的低成本优化信号：
"无用" + 原因（答非所问 / 资料里没有 / 引用错误）能直接告诉你该调切片、调检索还是补资料。
UNIQUE(message_id, user_id) 保证同一用户对同一条答案只能评一次，重复提交走更新。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ChatFeedback(Base):
    """答案反馈表：一行 = 一个用户对一条回答的一次评价。"""

    __tablename__ = "chat_feedback"
    __table_args__ = (
        UniqueConstraint("message_id", "user_id", name="uk_feedback_msg_user"),
        Index("idx_feedback_rating", "rating", "created_at"),
        {"comment": "答案反馈表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    message_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("message.id", ondelete="CASCADE"),
        nullable=False,
        comment="被评价的回答消息 ID",
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="评价用户 ID",
    )
    rating: Mapped[int] = mapped_column(
        TINYINT, nullable=False, comment="评价：1有用 -1无用"
    )
    reason: Mapped[str | None] = mapped_column(
        String(255), comment="无用原因：答非所问 / 资料里没有 / 引用错误 / 内容过时"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="评价时间"
    )
