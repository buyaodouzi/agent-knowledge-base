"""orchestration —— 多 Agent 编排：定义 + 成员 + 运行记录。

- agent_orchestration：一次协作的配置（主管 + 预算 + 人审开关）；
- orchestration_member：编排下的成员 Agent（worker/reviewer）；
- orchestration_run / orchestration_step：运行记录与每步 trace，供可观测与评估。
"""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AgentOrchestration(Base):
    """多 Agent 编排定义。"""

    __tablename__ = "agent_orchestration"
    __table_args__ = (
        Index("idx_orch_supervisor", "supervisor_agent_id"),
        {"comment": "多 Agent 编排定义表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="编排主键")
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="编排名称")
    description: Mapped[str | None] = mapped_column(String(512), comment="编排描述")
    supervisor_agent_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("agent.id"), nullable=False, comment="主管 Agent（负责拆解/分发/汇总）"
    )
    mode: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'supervisor'"), comment="编排模式：supervisor"
    )
    budget_points: Mapped[float] = mapped_column(
        Float, nullable=False, server_default=text("0"), comment="单次运行积分预算上限（0=不限）"
    )
    human_review: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否开启人机审批：1是 0否"
    )
    enabled: Mapped[int] = mapped_column(TINYINT, nullable=False, server_default=text("1"), comment="是否启用：1是 0否")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), comment="更新时间"
    )


class OrchestrationMember(Base):
    """编排成员关系。"""

    __tablename__ = "orchestration_member"
    __table_args__ = (
        Index("idx_member_orch", "orchestration_id"),
        {"comment": "编排成员表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="成员关系主键")
    orchestration_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("agent_orchestration.id", ondelete="CASCADE"), nullable=False, comment="所属编排 ID"
    )
    agent_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("agent.id"), nullable=False, comment="成员 Agent ID"
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'worker'"), comment="角色：worker/reviewer")
    order_seq: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="路由优先级，数字小者优先")
    enabled: Mapped[int] = mapped_column(TINYINT, nullable=False, server_default=text("1"), comment="是否启用：1是 0否")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间")


class OrchestrationRun(Base):
    """编排运行记录（一次多 Agent 协作）。"""

    __tablename__ = "orchestration_run"
    __table_args__ = (
        Index("idx_run_orch", "orchestration_id"),
        Index("idx_run_trace", "trace_id"),
        {"comment": "编排运行记录表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="运行记录主键")
    orchestration_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("agent_orchestration.id", ondelete="CASCADE"), nullable=False, comment="所属编排 ID"
    )
    conversation_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), comment="关联会话 ID（助手平台侧）")
    trace_id: Mapped[str | None] = mapped_column(String(64), comment="全链路追踪 ID")
    input: Mapped[str | None] = mapped_column(Text, comment="用户输入")
    output: Mapped[str | None] = mapped_column(Text, comment="最终答案")
    plan: Mapped[list | None] = mapped_column(JSON, comment="主管拆解计划")
    status: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'running'"), comment="状态：running/success/failed/interrupted")
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="总耗时（毫秒）")
    total_points: Mapped[float] = mapped_column(Float, nullable=False, server_default=text("0"), comment="本次消耗积分")
    error_msg: Mapped[str | None] = mapped_column(String(512), comment="失败原因")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间")


class OrchestrationStep(Base):
    """编排运行的单步 trace（主管拆解/成员执行）。"""

    __tablename__ = "orchestration_step"
    __table_args__ = (
        Index("idx_step_run", "run_id"),
        {"comment": "编排运行步骤表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="步骤主键")
    run_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("orchestration_run.id", ondelete="CASCADE"), nullable=False, comment="所属运行记录 ID"
    )
    step_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="步骤序号")
    agent_id: Mapped[int | None] = mapped_column(BIGINT(unsigned=True), comment="执行 Agent ID（主管步骤为空）")
    role: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'worker'"), comment="角色：supervisor/worker/reviewer")
    instruction: Mapped[str | None] = mapped_column(Text, comment="本步指令/子任务")
    output: Mapped[str | None] = mapped_column(Text, comment="本步输出")
    tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="本步 token 数")
    points: Mapped[float] = mapped_column(Float, nullable=False, server_default=text("0"), comment="本步积分")
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="本步耗时（毫秒）")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间")
