"""agent_run —— Agent 执行轨迹表：一次多步推理的完整记录。

为什么要有它：Agent 与普通问答的区别就是"会自己决定调用哪些工具、调几步"。
出问题时（答非所问、循环不停、工具报错）必须能看到每一步的入参与返回，
trace 字段就是这条黑盒的录像带；step_count 用于发现"一直绕圈"的异常运行。

与 retrieval_log 的分工：retrieval_log 记"检索这一小步"，agent_run 记"整场演出的剧本"。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AgentRun(Base):
    """Agent 执行轨迹表：一行一次 Agent 运行。"""

    __tablename__ = "agent_run"
    __table_args__ = (
        Index("idx_agent_run_session", "session_id"),
        Index("idx_agent_run_user_time", "user_id", "created_at"),
        {"comment": "Agent 执行轨迹表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    session_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("chat_session.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属会话 ID",
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="发起用户 ID（冗余），便于用户维度统计与配额控制",
    )
    message_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("message.id", ondelete="SET NULL"),
        comment="最终产出的回答消息 ID，把轨迹与用户看到的内容对应起来",
    )
    goal: Mapped[str | None] = mapped_column(String(512), comment="本次要达成的目标（通常是用户的问题）")
    status: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="状态：1进行中 2成功 3失败 4超步数中止"
    )
    step_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="实际步数，用于发现循环调用与优化提示词"
    )
    trace: Mapped[list | None] = mapped_column(
        JSON, comment="每步轨迹数组：工具名、入参、出参摘要、耗时、token 数"
    )
    total_tokens: Mapped[int | None] = mapped_column(Integer, comment="本次运行总 token 数，Agent 是成本大户")
    latency_ms: Mapped[int | None] = mapped_column(Integer, comment="端到端耗时毫秒")
    error_msg: Mapped[str | None] = mapped_column(String(512), comment="失败原因")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="开始时间"
    )
