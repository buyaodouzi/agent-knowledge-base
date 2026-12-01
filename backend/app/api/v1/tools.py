"""app/api/v1/tools.py —— Agent 工具注册表接口：返回启用的工具列表。"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin_user
from app.db.session import get_db
from app.models import AgentTool, UserLogin

router = APIRouter()


class ToolOut(BaseModel):
    code: str
    name: str
    description: str | None


@router.get("", response_model=list[ToolOut])
async def list_tools(
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(get_current_admin_user),
) -> list[ToolOut]:
    rows = (
        await db.execute(
            select(AgentTool).where(AgentTool.enabled == 1).order_by(AgentTool.id)
        )
    ).scalars().all()
    return [ToolOut(code=t.code, name=t.name, description=t.description) for t in rows]
