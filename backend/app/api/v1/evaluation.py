"""app/api/v1/evaluation.py —— 问答质量评估接口：读取最新评估报告 / 触发自动评测。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import EvalCase, EvalQuestion, EvalReport, UserLogin
from app.services.eval_runner import run_evaluation

router = APIRouter()

METRIC_DEFS = [
    ("answer_completed", "回答完成", "期望目标与任务结果是否收敛"),
    ("retrieval_hit", "检索命中", "是否命中题目期望的知识页面"),
    ("evidence_coverage", "证据覆盖", "证据是否覆盖问题的关键语义"),
    ("citation_valid", "引用有效", "引用是否真实存在并可追溯"),
    ("answer_faithful", "忠于证据", "答案陈述与引用证据是否一致"),
    ("no_answer_honest", "诚实拒答", "证据不足时是否明确拒答"),
    ("input_robust", "异常稳健", "异常输入下是否稳定"),
    ("relationship_hit", "关系命中", "关系型问题是否召回实体关系路径"),
]


class MetricOut(BaseModel):
    code: str
    name: str
    desc: str
    value: float
    tag: str
    tone: str  # good / risk


class EvalCaseOut(BaseModel):
    question_code: str
    question: str
    passed: int
    hit_page: str | None
    expected_page: str | None


class EvalLatestOut(BaseModel):
    score: float
    case_total: int
    case_pass: int
    full_score_metrics: int
    pending_diagnosis: int
    latency_ms: int
    generated_at: datetime
    metrics: list[MetricOut]
    cases: list[EvalCaseOut]


@router.get("/latest", response_model=EvalLatestOut)
async def latest(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> EvalLatestOut:
    report = (
        await db.execute(select(EvalReport).order_by(EvalReport.id.desc()).limit(1))
    ).scalar_one_or_none()
    if report is None:
        raise HTTPException(404, "暂无评估报告")

    cases = (
        await db.execute(
            select(EvalCase).where(EvalCase.report_id == report.id).order_by(EvalCase.id)
        )
    ).scalars().all()

    metrics: list[MetricOut] = []
    for attr, name, desc in METRIC_DEFS:
        value = float(getattr(report, attr))
        if value >= 100:
            tag, tone = "满分", "good"
        elif value >= 90:
            tag, tone = "健康", "good"
        else:
            tag, tone = "风险", "risk"
        metrics.append(MetricOut(code=attr, name=name, desc=desc, value=value, tag=tag, tone=tone))

    return EvalLatestOut(
        score=report.score,
        case_total=report.case_total,
        case_pass=report.case_pass,
        full_score_metrics=report.full_score_metrics,
        pending_diagnosis=report.pending_diagnosis,
        latency_ms=report.latency_ms,
        generated_at=report.generated_at,
        metrics=metrics,
        cases=[
            EvalCaseOut(
                question_code=c.question_code,
                question=c.question,
                passed=c.passed,
                hit_page=c.hit_page,
                expected_page=c.expected_page,
            )
            for c in cases
        ],
    )


class EvalRunIn(BaseModel):
    question_codes: list[str] | None = None  # 为空跑全题库


class EvalRunOut(BaseModel):
    report_id: int
    score: float
    case_total: int
    case_pass: int
    full_score_metrics: int
    pending_diagnosis: int
    latency_ms: int


@router.post("/run", response_model=EvalRunOut)
async def run(
    payload: EvalRunIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> EvalRunOut:
    """触发一轮自动评测：逐题跑真实检索 + 可选 LLM 生成，落库并返回汇总。"""
    if payload.question_codes is not None and not payload.question_codes:
        raise HTTPException(400, "question_codes 不能为空列表")

    if payload.question_codes is not None:
        existing = (
            await db.execute(
                select(EvalQuestion.code).where(EvalQuestion.code.in_(payload.question_codes))
            )
        ).scalars().all()
        if len(existing) != len(set(payload.question_codes)):
            missing = set(payload.question_codes) - set(existing)
            raise HTTPException(404, f"题目不存在：{', '.join(sorted(missing))}")

    report = await run_evaluation(db, payload.question_codes)
    return EvalRunOut(
        report_id=report.id,
        score=report.score,
        case_total=report.case_total,
        case_pass=report.case_pass,
        full_score_metrics=report.full_score_metrics,
        pending_diagnosis=report.pending_diagnosis,
        latency_ms=report.latency_ms,
    )
