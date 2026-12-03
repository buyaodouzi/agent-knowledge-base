"""app/schemas/admin.py —— 管理后台出入参模型。"""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    id: int
    username: str  # 用户账号
    name: str  # 用户名称
    email: str | None
    role_ids: list[int]
    is_active: bool


class RoleOut(BaseModel):
    id: int
    name: str
    permission_ids: list[int]
    user_ids: list[int]
    is_active: bool
    is_system: bool


class RoleCreate(BaseModel):
    name: str


class RoleUpdate(BaseModel):
    name: str | None = None
    permission_ids: list[int] | None = None


class PermissionOut(BaseModel):
    id: int
    name: str
    role_ids: list[int]
    is_active: bool


class PermissionCreate(BaseModel):
    name: str


class CatalogItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    version: str
    description: str | None
    status: str
    uploader_id: int | None
    uploaded_at: datetime


class CatalogItemCreate(BaseModel):
    name: str
    version: str = "1.0.0"
    description: str | None = None


class SkillOut(CatalogItemOut):
    """Skill 专属出参：额外暴露 parameters / entrypoint / 类型 / 指令内容，供助手平台构建 Agent 工具。"""

    parameters: dict | None = None
    entrypoint: str | None = None
    smoke_test: dict | None = None
    skill_type: str = "code"
    entry_file: str | None = None
    instructions: str | None = None


class SkillInvokeRequest(BaseModel):
    params: dict = {}


class SkillInvokeResponse(BaseModel):
    ok: bool
    result: str | None = None
    error: str | None = None


class McpOut(CatalogItemOut):
    """MCP 专属出参：暴露传输方式与启动配置，供助手平台连接。"""

    mcp_type: str = "stdio"
    command: str | None = None
    args: list | None = None
    env: dict | None = None
    url: str | None = None
    storage_path: str | None = None


class McpConfigCreate(BaseModel):
    """「新增 MCP」配置入参：stdio 需 command，http 需 url。"""

    name: str
    version: str = "1.0.0"
    description: str | None = None
    mcp_type: str = "stdio"
    command: str | None = None
    args: list | None = None
    env: dict | None = None
    url: str | None = None


class McpCallRequest(BaseModel):
    name: str
    arguments: dict = {}
