"""app/api/v1/orchestrations.py —— 多 Agent 编排：定义 CRUD + 运行记录。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import (
    Agent,
    AgentOrchestration,
    OrchestrationMember,
    OrchestrationRun,
    OrchestrationStep,
    UserLogin,
)
from app.schemas.admin import AgentOut

router = APIRouter()


# ---------- 出入参 ----------

class MemberIn(BaseModel):
    agent_id: int
    role: str = "worker"
    order_seq: int = 0
    enabled: int = 1


class OrchestrationIn(BaseModel):
    name: str
    description: str | None = None
    supervisor_agent_id: int
    budget_points: float = 0.0
    human_review: int = 0
    enabled: int = 1
    members: list[MemberIn] = []


class OrchestrationBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    supervisor_agent_id: int
    mode: str
    budget_points: float
    human_review: int
    enabled: int
    member_count: int = 0
    created_at: datetime


class MemberOut(BaseModel):
    agent_id: int
    role: str
    order_seq: int
    enabled: int
    agent: AgentOut | None = None


class OrchestrationDetail(BaseModel):
    id: int
    name: str
    description: str | None
    supervisor_agent_id: int
    mode: str
    budget_points: float
    human_review: int
    enabled: int
    supervisor: AgentOut | None = None
    members: list[MemberOut] = []


class StepIn(BaseModel):
    step_no: int
    agent_id: int | None = None
    role: str = "worker"
    instruction: str | None = None
    output: str | None = None
    tokens: int = 0
    points: float = 0.0
    latency_ms: int = 0


class RunIn(BaseModel):
    conversation_id: int | None = None
    trace_id: str | None = None
    input: str | None = None
    output: str | None = None
    plan: list | None = None
    status: str = "success"
    latency_ms: int = 0
    total_points: float = 0.0
    error_msg: str | None = None
    steps: list[StepIn] = []


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    orchestration_id: int
    trace_id: str | None
    status: str
    latency_ms: int
    total_points: float
    error_msg: str | None
    created_at: datetime


def _agent_out(a: Agent | None) -> AgentOut | None:
    if a is None:
        return None
    return AgentOut(
        id=a.id, name=a.name, description=a.description, model=a.model,
        system_prompt=a.system_prompt, temperature=a.temperature,
        tool_ids=a.tool_ids or [], skill_ids=a.skill_ids or [],
        mcp_ids=a.mcp_ids or [], kb_ids=a.kb_ids or [],
        is_default=bool(a.is_default), enabled=a.enabled,
    )


async def _agent_map(db: AsyncSession, ids: list[int]) -> dict[int, Agent]:
    if not ids:
        return {}
    rows = (await db.execute(select(Agent).where(Agent.id.in_(ids)))).scalars().all()
    return {a.id: a for a in rows}


async def _detail(db: AsyncSession, orch: AgentOrchestration) -> OrchestrationDetail:
    members = (
        await db.execute(
            select(OrchestrationMember)
            .where(OrchestrationMember.orchestration_id == orch.id)
            .order_by(OrchestrationMember.order_seq, OrchestrationMember.id)
        )
    ).scalars().all()
    agent_ids = [orch.supervisor_agent_id] + [m.agent_id for m in members]
    amap = await _agent_map(db, agent_ids)
    return OrchestrationDetail(
        id=orch.id, name=orch.name, description=orch.description,
        supervisor_agent_id=orch.supervisor_agent_id, mode=orch.mode,
        budget_points=orch.budget_points, human_review=orch.human_review,
        enabled=orch.enabled,
        supervisor=_agent_out(amap.get(orch.supervisor_agent_id)),
        members=[
            MemberOut(
                agent_id=m.agent_id, role=m.role, order_seq=m.order_seq,
                enabled=m.enabled, agent=_agent_out(amap.get(m.agent_id)),
            )
            for m in members
        ],
    )


@router.get("", response_model=list[OrchestrationBrief])
async def list_orchestrations(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[OrchestrationBrief]:
    rows = (await db.execute(select(AgentOrchestration).order_by(AgentOrchestration.id))).scalars().all()
    counts: dict[int, int] = {}
    if rows:
        members = (
            await db.execute(
                select(OrchestrationMember.orchestration_id).where(
                    OrchestrationMember.orchestration_id.in_([r.id for r in rows])
                )
            )
        ).all()
        for (oid,) in members:
            counts[oid] = counts.get(oid, 0) + 1
    return [
        OrchestrationBrief(
            id=r.id, name=r.name, description=r.description,
            supervisor_agent_id=r.supervisor_agent_id, mode=r.mode,
            budget_points=r.budget_points, human_review=r.human_review,
            enabled=r.enabled, member_count=counts.get(r.id, 0), created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("", response_model=OrchestrationDetail)
async def create_orchestration(
    payload: OrchestrationIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> OrchestrationDetail:
    sup = await db.get(Agent, payload.supervisor_agent_id)
    if sup is None:
        raise HTTPException(404, "主管 Agent 不存在")
    orch = AgentOrchestration(
        name=payload.name, description=payload.description,
        supervisor_agent_id=payload.supervisor_agent_id,
        budget_points=payload.budget_points, human_review=payload.human_review,
        enabled=payload.enabled,
    )
    db.add(orch)
    await db.commit()
    await db.refresh(orch)
    for m in payload.members:
        if await db.get(Agent, m.agent_id) is None:
            raise HTTPException(404, f"成员 Agent {m.agent_id} 不存在")
        db.add(
            OrchestrationMember(
                orchestration_id=orch.id, agent_id=m.agent_id, role=m.role,
                order_seq=m.order_seq, enabled=m.enabled,
            )
        )
    await db.commit()
    return await _detail(db, orch)


@router.get("/{orch_id}", response_model=OrchestrationDetail)
async def get_orchestration(
    orch_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> OrchestrationDetail:
    orch = await db.get(AgentOrchestration, orch_id)
    if orch is None:
        raise HTTPException(404, "编排不存在")
    return await _detail(db, orch)


@router.patch("/{orch_id}", response_model=OrchestrationDetail)
async def update_orchestration(
    orch_id: int,
    payload: OrchestrationIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> OrchestrationDetail:
    orch = await db.get(AgentOrchestration, orch_id)
    if orch is None:
        raise HTTPException(404, "编排不存在")
    if await db.get(Agent, payload.supervisor_agent_id) is None:
        raise HTTPException(404, "主管 Agent 不存在")
    orch.name = payload.name
    orch.description = payload.description
    orch.supervisor_agent_id = payload.supervisor_agent_id
    orch.budget_points = payload.budget_points
    orch.human_review = payload.human_review
    orch.enabled = payload.enabled
    await db.execute(delete(OrchestrationMember).where(OrchestrationMember.orchestration_id == orch_id))
    for m in payload.members:
        if await db.get(Agent, m.agent_id) is None:
            raise HTTPException(404, f"成员 Agent {m.agent_id} 不存在")
        db.add(
            OrchestrationMember(
                orchestration_id=orch_id, agent_id=m.agent_id, role=m.role,
                order_seq=m.order_seq, enabled=m.enabled,
            )
        )
    await db.commit()
    return await _detail(db, orch)


@router.delete("/{orch_id}")
async def delete_orchestration(
    orch_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    orch = await db.get(AgentOrchestration, orch_id)
    if orch is None:
        raise HTTPException(404, "编排不存在")
    await db.delete(orch)
    await db.commit()
    return {"ok": True}


# ---------- 运行记录（由助手平台回调写入） ----------

@router.post("/{orch_id}/runs", response_model=RunOut)
async def record_run(
    orch_id: int,
    payload: RunIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> RunOut:
    orch = await db.get(AgentOrchestration, orch_id)
    if orch is None:
        raise HTTPException(404, "编排不存在")
    run = OrchestrationRun(
        orchestration_id=orch_id, conversation_id=payload.conversation_id,
        trace_id=payload.trace_id, input=payload.input, output=payload.output,
        plan=payload.plan, status=payload.status, latency_ms=payload.latency_ms,
        total_points=payload.total_points, error_msg=payload.error_msg,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    for s in payload.steps:
        db.add(
            OrchestrationStep(
                run_id=run.id, step_no=s.step_no, agent_id=s.agent_id, role=s.role,
                instruction=s.instruction, output=s.output, tokens=s.tokens,
                points=s.points, latency_ms=s.latency_ms,
            )
        )
    await db.commit()
    return run


@router.get("/{orch_id}/runs", response_model=list[RunOut])
async def list_runs(
    orch_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[RunOut]:
    rows = (
        await db.execute(
            select(OrchestrationRun)
            .where(OrchestrationRun.orchestration_id == orch_id)
            .order_by(OrchestrationRun.id.desc())
            .limit(50)
        )
    ).scalars().all()
    return list(rows)


class StepOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    step_no: int
    agent_id: int | None
    role: str
    instruction: str | None
    output: str | None
    tokens: int
    points: float
    latency_ms: int


class RunDetail(RunOut):
    input: str | None
    output: str | None
    plan: list | None
    steps: list[StepOut] = []


@router.get("/runs/{run_id}", response_model=RunDetail)
async def get_run(
    run_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> RunDetail:
    run = await db.get(OrchestrationRun, run_id)
    if run is None:
        raise HTTPException(404, "运行记录不存在")
    steps = (
        await db.execute(
            select(OrchestrationStep)
            .where(OrchestrationStep.run_id == run_id)
            .order_by(OrchestrationStep.step_no)
        )
    ).scalars().all()
    return RunDetail(
        id=run.id, orchestration_id=run.orchestration_id, trace_id=run.trace_id,
        status=run.status, latency_ms=run.latency_ms, total_points=run.total_points,
        error_msg=run.error_msg, created_at=run.created_at,
        input=run.input, output=run.output, plan=run.plan,
        steps=[StepOut.model_validate(s) for s in steps],
    )
