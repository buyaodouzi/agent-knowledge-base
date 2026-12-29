"""app/api/v1/users.py —— 用户管理接口：列表、启用禁用、更改角色（异步）。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import Agent, LlmProvider, Role, UserAgent, UserInfo, UserLogin, UserModel, UserPlatform, UserRole
from app.schemas.admin import UserOut, UserWithModelsOut

router = APIRouter()


async def _list_users(db: AsyncSession) -> list[UserOut]:
    rows = (await db.execute(select(UserLogin).order_by(UserLogin.id))).scalars().all()
    model_rows = (
        await db.execute(
            select(UserModel.user_id, LlmProvider.model)
            .join(LlmProvider, LlmProvider.id == UserModel.llm_provider_id)
        )
    ).all()
    models_by_user: dict[int, list[str]] = {}
    for user_id, model_name in model_rows:
        models_by_user.setdefault(user_id, []).append(model_name)
    agent_rows = (
        await db.execute(
            select(UserAgent.user_id, Agent.name)
            .join(Agent, Agent.id == UserAgent.agent_id)
        )
    ).all()
    agents_by_user: dict[int, list[str]] = {}
    for user_id, agent_name in agent_rows:
        agents_by_user.setdefault(user_id, []).append(agent_name)
    result = []
    for u in rows:
        info = await db.get(UserInfo, u.id)
        platform = await db.get(UserPlatform, u.id)
        role_ids = [
            r.role_id
            for r in (await db.execute(select(UserRole).where(UserRole.user_id == u.id))).scalars()
        ]
        result.append(
            UserOut(
                id=u.id,
                username=u.username,
                name=(info.nickname if info and info.nickname else u.username),
                email=info.email if info else None,
                role_ids=role_ids,
                is_active=(platform.status == 1 if platform else True),
                models=models_by_user.get(u.id, []),
                agents=agents_by_user.get(u.id, []),
            )
        )
    return result


@router.get("", response_model=list[UserOut])
async def list_users(db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> list[UserOut]:
    return await _list_users(db)


@router.get("/with-models", response_model=list[UserWithModelsOut])
async def list_users_with_models(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[UserWithModelsOut]:
    """已启用且已分配模型的用户（额度管理下拉与模型回显用）。"""
    rows = (
        await db.execute(
            select(UserModel.user_id, LlmProvider.id, LlmProvider.model)
            .join(LlmProvider, LlmProvider.id == UserModel.llm_provider_id)
        )
    ).all()
    by_user: dict[int, list[tuple[int, str]]] = {}
    for user_id, model_id, model_name in rows:
        by_user.setdefault(user_id, []).append((model_id, model_name))
    result: list[UserWithModelsOut] = []
    for user_id, models in by_user.items():
        login = await db.get(UserLogin, user_id)
        if login is None:
            continue
        platform = await db.get(UserPlatform, user_id)
        if platform is None or platform.status != 1:
            continue  # 只显示已启用的用户
        info = await db.get(UserInfo, user_id)
        username = login.username
        result.append(
            UserWithModelsOut(
                user_id=user_id,
                username=username,
                name=(info.nickname if info and info.nickname else username),
                models=[m[1] for m in models],
                model_ids=[m[0] for m in models],
            )
        )
    result.sort(key=lambda x: x.user_id)
    return result


@router.patch("/{user_id}/status", response_model=UserOut)
async def toggle_user_status(user_id: int, db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> UserOut:
    platform = await db.get(UserPlatform, user_id)
    if platform is None:
        raise HTTPException(404, "用户不存在")
    platform.status = 0 if platform.status == 1 else 1
    await db.commit()
    users = await _list_users(db)
    return next((u for u in users if u.id == user_id), users[0])


@router.patch("/{user_id}/roles", response_model=UserOut)
async def update_user_roles(user_id: int, role_ids: list[int], db: AsyncSession = Depends(get_db), current_user: UserLogin = Depends(get_current_admin_user)) -> UserOut:
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    for rid in role_ids:
        if await db.get(Role, rid) is None:
            raise HTTPException(400, f"角色 {rid} 不存在")
    await db.execute(delete(UserRole).where(UserRole.user_id == user_id))
    for rid in role_ids:
        db.add(UserRole(user_id=user_id, role_id=rid))
    await db.commit()
    users = await _list_users(db)
    return next((u for u in users if u.id == user_id), users[0])


@router.get("/{user_id}/models", response_model=list[int])
async def get_user_models(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[int]:
    """查询用户已分配的模型 ID 列表。"""
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    rows = (
        await db.execute(select(UserModel.llm_provider_id).where(UserModel.user_id == user_id))
    ).scalars().all()
    return list(rows)


@router.put("/{user_id}/models", response_model=list[int])
async def set_user_models(
    user_id: int,
    model_ids: list[int],
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[int]:
    """设置（替换）用户已分配的模型。"""
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    for mid in model_ids:
        if await db.get(LlmProvider, mid) is None:
            raise HTTPException(400, f"模型 {mid} 不存在")
    await db.execute(delete(UserModel).where(UserModel.user_id == user_id))
    for mid in model_ids:
        db.add(UserModel(user_id=user_id, llm_provider_id=mid))
    await db.commit()
    return model_ids


@router.get("/{user_id}/agents", response_model=list[int])
async def get_user_agents(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[int]:
    """查询用户已分配的 Agent ID 列表。"""
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    rows = (
        await db.execute(select(UserAgent.agent_id).where(UserAgent.user_id == user_id))
    ).scalars().all()
    return list(rows)


async def _assign_agent_models(db: AsyncSession, user_id: int, agents: list[Agent]) -> None:
    """把选中 Agent 所用模型追加分配给用户（增量，不覆盖/不删除既有模型分配）。"""
    model_names = {a.model for a in agents if a and a.model}
    if not model_names:
        return
    providers = (
        await db.execute(select(LlmProvider).where(LlmProvider.model.in_(model_names)))
    ).scalars().all()
    existing = {
        mid
        for mid in (
            await db.execute(select(UserModel.llm_provider_id).where(UserModel.user_id == user_id))
        ).scalars()
    }
    for p in providers:
        if p.id not in existing:
            db.add(UserModel(user_id=user_id, llm_provider_id=p.id))


@router.put("/{user_id}/agents", response_model=list[int])
async def set_user_agents(
    user_id: int,
    agent_ids: list[int],
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[int]:
    """设置（替换）用户已分配的 Agent，并自动追加分配这些 Agent 所用的模型。"""
    if await db.get(UserLogin, user_id) is None:
        raise HTTPException(404, "用户不存在")
    agents: list[Agent] = []
    for aid in agent_ids:
        a = await db.get(Agent, aid)
        if a is None:
            raise HTTPException(400, f"Agent {aid} 不存在")
        agents.append(a)
    await db.execute(delete(UserAgent).where(UserAgent.user_id == user_id))
    for aid in agent_ids:
        db.add(UserAgent(user_id=user_id, agent_id=aid))
    await _assign_agent_models(db, user_id, agents)
    await db.commit()
    return agent_ids
