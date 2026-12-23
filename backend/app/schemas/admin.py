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
    models: list[str] = []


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
    """「注册 MCP 连接」入参：连接远程 http 端点。"""

    name: str
    version: str = "1.0.0"
    description: str | None = None
    url: str


class McpCallRequest(BaseModel):
    name: str
    arguments: dict = {}


# ---------- 模型接入（llm_provider）----------
class LlmProviderOut(BaseModel):
    id: int
    purpose: int
    provider: str
    model: str
    api_base: str | None
    has_key: bool
    api_key_masked: str
    dimension: int | None
    temperature: float | None = None
    num_ctx: int | None = None
    is_default: int
    enabled: int
    remark: str | None
    created_at: datetime


class LlmProviderCreate(BaseModel):
    purpose: int = 1  # 1对话 2嵌入 3重排
    provider: str
    model: str
    api_base: str | None = None
    api_key: str | None = None
    temperature: float | None = None  # 对话模型温度；NULL=全局默认
    num_ctx: int | None = None  # 对话模型上下文长度；NULL=全局默认
    is_default: int = 0
    enabled: int = 1
    remark: str | None = None


class LlmProviderUpdate(BaseModel):
    provider: str | None = None
    model: str | None = None
    api_base: str | None = None
    api_key: str | None = None  # 传空字符串表示不修改
    temperature: float | None = None
    num_ctx: int | None = None
    is_default: int | None = None
    enabled: int | None = None
    remark: str | None = None


class ModelCatalogItem(BaseModel):
    provider: str
    api_base: str
    models: list[str]


class QuotaItemOut(BaseModel):
    user_id: int
    username: str
    name: str
    models: list[str]
    model_ids: list[int]
    quota_tokens: int
    used_tokens: int
    quota_points: float = 0
    used_points: float = 0
    enabled: int


class RechargeIn(BaseModel):
    user_id: int
    amount_yuan: float


class RechargeOut(BaseModel):
    ok: bool
    points: float
    quota_points: float
    used_points: float


class QuotaUpsert(BaseModel):
    quota_tokens: int = 0
    quota_points: float = 0
    enabled: int = 1
    model_ids: list[int] = []


class UserWithModelsOut(BaseModel):
    user_id: int
    username: str
    name: str
    models: list[str]
    model_ids: list[int]


class QuotaPoolOut(BaseModel):
    total_quota: int


class QuotaPoolIn(BaseModel):
    total_quota: int


class UsageItemOut(BaseModel):
    model_id: int
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    count: int
    points: float = 0


class UsageRecordIn(BaseModel):
    user_id: int
    llm_provider_id: int
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int | None = None


class QuotaCheckOut(BaseModel):
    allowed: bool
    remaining: float | None = None


class QuotaConsumeIn(BaseModel):
    username: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


class QuotaConsumeOut(BaseModel):
    ok: bool
    remaining: float | None = None
    points: float = 0.0


class ModelConfigOut(BaseModel):
    provider: str
    model: str
    api_base: str
    api_key: str


class AgentIn(BaseModel):
    name: str
    description: str | None = None
    model: str
    system_prompt: str | None = None
    temperature: float = 0.7
    tool_ids: list[int] = []
    skill_ids: list[int] = []
    mcp_ids: list[int] = []
    kb_ids: list[int] = []
    is_default: bool = False
    enabled: int = 1


class AgentOut(BaseModel):
    id: int
    name: str
    description: str | None
    model: str
    system_prompt: str | None
    temperature: float
    tool_ids: list[int]
    skill_ids: list[int]
    mcp_ids: list[int]
    kb_ids: list[int]
    is_default: bool
    enabled: int
