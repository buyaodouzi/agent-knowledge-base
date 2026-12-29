"""app/api/v1/agents.py —— Agent 配置 CRUD。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Agent, AgentOrchestration, OrchestrationMember, UserAgent, UserLogin
from app.schemas.admin import AgentIn, AgentOut

router = APIRouter()


def _to_out(a: Agent, kind: str = "single") -> AgentOut:
    return AgentOut(
        id=a.id,
        name=a.name,
        description=a.description,
        model=a.model,
        system_prompt=a.system_prompt,
        temperature=a.temperature,
        tool_ids=a.tool_ids or [],
        skill_ids=a.skill_ids or [],
        mcp_ids=a.mcp_ids or [],
        kb_ids=a.kb_ids or [],
        is_default=bool(a.is_default),
        enabled=a.enabled,
        kind=kind,
    )


async def _agent_kinds(db: AsyncSession) -> tuple[set[int], set[int]]:
    """返回 (主管 Agent id 集合, 成员 Agent id 集合)，用于区分单/多 Agent。"""
    supervisors = set(
        (await db.execute(select(AgentOrchestration.supervisor_agent_id))).scalars().all()
    )
    members = set(
        (await db.execute(select(OrchestrationMember.agent_id))).scalars().all()
    )
    return supervisors, members


@router.get("", response_model=list[AgentOut])
async def list_agents(
    username: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[AgentOut]:
    stmt = select(Agent).order_by(Agent.id)
    if username is not None:
        user = (
            await db.execute(select(UserLogin).where(UserLogin.username == username))
        ).scalar_one_or_none()
        if user is None:
            return []
        stmt = stmt.where(
            Agent.id.in_(select(UserAgent.agent_id).where(UserAgent.user_id == user.id))
        )
    rows = (await db.execute(stmt)).scalars().all()
    supervisors, members = await _agent_kinds(db)

    def kind(aid: int) -> str:
        if aid in supervisors:
            return "supervisor"
        if aid in members:
            return "member"
        return "single"

    return [_to_out(a, kind(a.id)) for a in rows]


@router.get("/{agent_id}", response_model=AgentOut)
async def get_agent(
    agent_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> AgentOut:
    a = await db.get(Agent, agent_id)
    if a is None:
        raise HTTPException(404, "Agent 不存在")
    supervisors, members = await _agent_kinds(db)
    kind = "supervisor" if agent_id in supervisors else ("member" if agent_id in members else "single")
    return _to_out(a, kind)


@router.post("", response_model=AgentOut)
async def create_agent(
    payload: AgentIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> AgentOut:
    a = Agent(**payload.model_dump())
    db.add(a)
    await db.commit()
    await db.refresh(a)
    return _to_out(a)


@router.patch("/{agent_id}", response_model=AgentOut)
async def update_agent(
    agent_id: int,
    payload: AgentIn,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> AgentOut:
    a = await db.get(Agent, agent_id)
    if a is None:
        raise HTTPException(404, "Agent 不存在")
    for k, v in payload.model_dump().items():
        setattr(a, k, v)
    await db.commit()
    await db.refresh(a)
    return _to_out(a)


@router.delete("/{agent_id}")
async def delete_agent(
    agent_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> dict:
    a = await db.get(Agent, agent_id)
    if a is None:
        raise HTTPException(404, "Agent 不存在")
    await db.delete(a)
    await db.commit()
    return {"ok": True}
