"""app/api/v1/containers.py —— 容器管理：查看/控制助手平台每用户容器组（仅系统管理员）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.core.config import settings
from app.db.session import get_db
from app.models import AuditLog, UserLogin
from app.services import container_manager

router = APIRouter()


class InstancePvc(BaseModel):
    name: str = ""
    phase: str = "Absent"
    capacity: str = ""


class InstanceOut(BaseModel):
    user_id: str = ""
    name: str = ""
    replicas: int = 0
    ready_replicas: int = 0
    phase: str = "Sleeping"
    image: str = ""
    restarted_at: str | None = None
    pvc: InstancePvc = InstancePvc()
    created_at: str | None = None


class InstanceListOut(BaseModel):
    connected: bool
    instances: list[InstanceOut] = []
    detail: str | None = None


class InstanceDetailOut(BaseModel):
    connected: bool
    instance: InstanceOut | None = None
    detail: str | None = None


class ActionOut(BaseModel):
    connected: bool
    result: dict | None = None
    detail: str | None = None


def _check_enabled() -> None:
    if not settings.container_mgmt_enabled:
        raise HTTPException(404, "容器管理未启用")


async def _audit(
    db: AsyncSession,
    operator: UserLogin,
    action: str,
    target_user_id: str,
    detail: str | None = None,
) -> None:
    db.add(
        AuditLog(
            operator_id=operator.id,
            action=action,
            target_user_id=target_user_id,
            detail=(detail or "")[:512],
        )
    )
    await db.commit()


@router.get("", response_model=InstanceListOut)
async def list_containers(
    current_user: UserLogin = Depends(require_admin),
) -> InstanceListOut:
    _check_enabled()
    body = await container_manager.list_instances()
    return InstanceListOut(
        connected=bool(body.get("connected")),
        instances=[InstanceOut.model_validate(i) for i in body.get("instances", [])],
        detail=body.get("detail"),
    )


@router.get("/{user_id}", response_model=InstanceDetailOut)
async def get_container(
    user_id: str,
    current_user: UserLogin = Depends(require_admin),
) -> InstanceDetailOut:
    _check_enabled()
    body = await container_manager.get_instance(user_id)
    inst = body.get("instance")
    return InstanceDetailOut(
        connected=bool(body.get("connected")),
        instance=InstanceOut.model_validate(inst) if inst else None,
        detail=body.get("detail"),
    )


async def _mutate(
    user_id: str,
    action: str,
    current_user: UserLogin,
    db: AsyncSession,
    delete_pvc: bool = True,
) -> ActionOut:
    _check_enabled()
    body = await container_manager.mutate(user_id, action, delete_pvc=delete_pvc)
    if body.get("connected"):
        detail = f"delete_pvc={delete_pvc}" if action == "delete" else None
        await _audit(db, current_user, f"container.{action}", user_id, detail)
    return ActionOut(
        connected=bool(body.get("connected")),
        result=body.get("result"),
        detail=body.get("detail"),
    )


@router.post("/{user_id}/wake", response_model=ActionOut)
async def wake_container(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> ActionOut:
    return await _mutate(user_id, "wake", current_user, db)


@router.post("/{user_id}/sleep", response_model=ActionOut)
async def sleep_container(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> ActionOut:
    return await _mutate(user_id, "sleep", current_user, db)


@router.post("/{user_id}/restart", response_model=ActionOut)
async def restart_container(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> ActionOut:
    return await _mutate(user_id, "restart", current_user, db)


@router.delete("/{user_id}", response_model=ActionOut)
async def delete_container(
    user_id: str,
    delete_pvc: bool = True,
    db: AsyncSession = Depends(get_db),
    current_user: UserLogin = Depends(require_admin),
) -> ActionOut:
    return await _mutate(user_id, "delete", current_user, db, delete_pvc=delete_pvc)
