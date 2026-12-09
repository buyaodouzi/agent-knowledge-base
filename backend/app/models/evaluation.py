"""evaluation —— 问答质量评估：题库 + 用例结果 + 评估报告（落库，不做实时 LLM 评测）。"""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, JSON, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class EvalQuestion(Base):
    """评测题库：一道题，参考答案只写期望命中的知识页/主题，不写死整段答案。"""

    __tablename__ = "eval_question"
    __table_args__ = (
        Index("idx_eq_code", "code", unique=True),
        {"comment": "评估题库表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="题目主键"
    )
    code: Mapped[str] = mapped_column(String(16), nullable=False, comment="题目编号，如 C01")
    question: Mapped[str] = mapped_column(String(512), nullable=False, comment="题目正文")
    expected_page: Mapped[str | None] = mapped_column(String(255), comment="期望命中的知识页")
    expected_topic: Mapped[str | None] = mapped_column(String(64), comment="期望主题/部门")
    metric_codes: Mapped[list | None] = mapped_column(JSON, comment="该题考察的指标维度")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )


class EvalReport(Base):
    """评估报告：一次评测的 7 维指标与总体成绩。"""

    __tablename__ = "eval_report"
    __table_args__ = ({"comment": "评估报告表"},)

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="报告主键"
    )
    score: Mapped[float] = mapped_column(Float, nullable=False, comment="质量总分 0-100")
    answer_completed: Mapped[float] = mapped_column(Float, nullable=False, default=100, comment="回答完成")
    retrieval_hit: Mapped[float] = mapped_column(Float, nullable=False, default=0, comment="检索命中")
    evidence_coverage: Mapped[float] = mapped_column(Float, nullable=False, default=0, comment="证据覆盖")
    citation_valid: Mapped[float] = mapped_column(Float, nullable=False, default=100, comment="引用有效")
    answer_faithful: Mapped[float] = mapped_column(Float, nullable=False, default=100, comment="忠于证据")
    no_answer_honest: Mapped[float] = mapped_column(Float, nullable=False, default=100, comment="诚实拒答")
    input_robust: Mapped[float] = mapped_column(Float, nullable=False, default=100, comment="异常稳健")
    relationship_hit: Mapped[float] = mapped_column(Float, nullable=False, default=100, comment="关系命中")
    case_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="评测题总数")
    case_pass: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="全项通过题数")
    full_score_metrics: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="满分指标数")
    pending_diagnosis: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="待诊断用例数")
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0, comment="评估耗时（毫秒）")
    generated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="生成时间"
    )


class EvalCase(Base):
    """评测用例结果：每道题在每个报告下的一条结果。"""

    __tablename__ = "eval_case"
    __table_args__ = (
        Index("idx_ec_report", "report_id"),
        {"comment": "评估用例结果表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="用例结果主键"
    )
    report_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("eval_report.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属报告 ID",
    )
    question_code: Mapped[str] = mapped_column(String(16), nullable=False, comment="题目编号")
    question: Mapped[str] = mapped_column(String(512), nullable=False, comment="题目正文快照")
    passed: Mapped[int] = mapped_column(TINYINT, nullable=False, default=0, comment="是否全项通过 0/1")
    hit_page: Mapped[str | None] = mapped_column(String(255), comment="实际命中页")
    expected_page: Mapped[str | None] = mapped_column(String(255), comment="期望命中页")
    metric_scores: Mapped[dict | None] = mapped_column(JSON, comment="该题各维度得分")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
