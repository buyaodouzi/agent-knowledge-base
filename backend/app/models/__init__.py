"""app.models —— 全部 ORM 模型的统一导出入口（共 22 张表）。

为什么必须在这里逐个导入：
SQLAlchemy 只有在模型类被真正导入执行后，才会把它注册进 Base.metadata。
建表（Base.metadata.create_all）与 Alembic 自动生成迁移都依赖这份注册结果。
**漏导入不会报错，但那张表就是不会被创建** —— 这是这类项目最常见的低级事故。

模块划分：
- 登录与资料：user_login、user_credential、user_platform、user_info
- 认证周边：user_token、user_login_log、verify_code
- 权限体系：role、permission、user_role、role_permission、knowledge_base、user_knowledge_base
- 知识库：document、chunk
- 对话：chat_session、message、chat_feedback、retrieval_log
- Agent 与模型：agent_run、agent_tool、llm_provider

表之间的身份主线：
user_login.id 是全局用户 ID，user_credential / user_platform / user_info 以它为
主键做一对一扩展；user_token、user_role、user_knowledge_base、document、chat_session、
message、chat_feedback、retrieval_log、agent_run 均通过它关联到人。

已明确不建的表：sys_region（行政区划字典）—— 户籍地址改为自解析或实名接口回填，
不引入需要额外导入维护的字典表。

每个字段的用途写在模型列的 comment 参数里；精确的 MySQL 类型（BIGINT UNSIGNED、
TINYINT、MEDIUMTEXT 等）以 backend/migrations/sql/001_schema_init.sql 为准。

依赖提醒：本包依赖 app.db.base 中的 Base（声明式基类），实现 Base 之前
import app.models 会失败，这是正常的骨架状态。
"""
from app.models.agent import Agent
from app.models.agent_run import AgentRun
from app.models.agent_tool import AgentTool
from app.models.audit_log import AuditLog
from app.models.chat_feedback import ChatFeedback
from app.models.chat_session import ChatSession
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.document_process_job import DocumentProcessJob
from app.models.evaluation import EvalCase, EvalQuestion, EvalReport
from app.models.graph import GraphEdge, GraphNode
from app.models.knowledge_base import KnowledgeBase
from app.models.llm_provider import LlmProvider
from app.models.llm_usage_log import LlmUsageLog
from app.models.message import Message
from app.models.orchestration import AgentOrchestration, OrchestrationMember, OrchestrationRun, OrchestrationStep
from app.models.permission import Permission
from app.models.recharge_log import RechargeLog
from app.models.retrieval_log import RetrievalLog
from app.models.role import Role
from app.models.role_permission import RolePermission
from app.models.skill import Skill
from app.models.system_config import SystemConfig
from app.models.trace_log import TraceLog
from app.models.trace_span import TraceSpan
from app.models.mcp import Mcp
from app.models.novel import NovelBranch, NovelChapter, NovelCharacter, NovelFact, NovelForeshadow, NovelProject
from app.models.user_agent import UserAgent
from app.models.user_credential import UserCredential
from app.models.user_info import UserInfo
from app.models.user_knowledge_base import UserKnowledgeBase
from app.models.user_login import UserLogin
from app.models.user_login_log import UserLoginLog
from app.models.user_model import UserModel
from app.models.user_platform import UserPlatform
from app.models.user_quota import UserQuota
from app.models.user_role import UserRole
from app.models.user_token import UserToken
from app.models.verify_code import VerifyCode
from app.models.wiki_page import WikiPage

__all__ = [
    # 登录与资料
    "UserLogin",
    "UserCredential",
    "UserPlatform",
    "UserInfo",
    # 认证周边
    "UserToken",
    "UserLoginLog",
    "VerifyCode",
    # 权限体系
    "Role",
    "Permission",
    "UserRole",
    "RolePermission",
    "KnowledgeBase",
    "UserKnowledgeBase",
    # 目录（管理后台上传/发布）
    "Skill",
    "Mcp",
    # 知识库
    "Document",
    "Chunk",
    "DocumentProcessJob",
    "WikiPage",
    "GraphNode",
    "GraphEdge",
    # 评估
    "EvalQuestion",
    "EvalReport",
    "EvalCase",
    # 审计
    "AuditLog",
    # 对话
    "ChatSession",
    "Message",
    "ChatFeedback",
    "RetrievalLog",
    "RechargeLog",
    # Agent 与模型
    "Agent",
    "AgentRun",
    "AgentTool",
    "LlmProvider",
    "LlmUsageLog",
    "UserAgent",
    "UserModel",
    "UserQuota",
    "SystemConfig",
    # 监控中心
    "TraceSpan",
    "TraceLog",
    # 多 Agent 编排
    "AgentOrchestration",
    "OrchestrationMember",
    "OrchestrationRun",
    "OrchestrationStep",
    # 小说创作台账
    "NovelProject",
    "NovelCharacter",
    "NovelFact",
    "NovelForeshadow",
    "NovelChapter",
    "NovelBranch",
]
