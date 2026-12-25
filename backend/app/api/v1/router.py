"""app/api/v1/router.py —— v1 路由汇总：聚合用户/角色/权限/skill/mcp。"""
from fastapi import APIRouter

from app.api.v1 import agents, audit_logs, auth, containers, documents, evaluation, graph, knowledge_bases, llm_providers, llm_quota, mcps, novels, observability, orchestrations, permissions, retrieve, retrieve_config, roles, skills, tools, users, wiki

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(tools.router, prefix="/tools", tags=["tools"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(orchestrations.router, prefix="/orchestrations", tags=["orchestrations"])
api_router.include_router(
    knowledge_bases.router, prefix="/knowledge-bases", tags=["knowledge-bases"]
)
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(permissions.router, prefix="/permissions", tags=["permissions"])
api_router.include_router(skills.router, prefix="/skills", tags=["skills"])
api_router.include_router(mcps.router, prefix="/mcps", tags=["mcps"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(retrieve.router, prefix="/retrieve", tags=["retrieve"])
api_router.include_router(
    retrieve_config.router, prefix="/retrieve-config", tags=["retrieve-config"]
)
api_router.include_router(wiki.router, prefix="/wiki", tags=["wiki"])
api_router.include_router(graph.router, prefix="/knowledge-graph", tags=["knowledge-graph"])
api_router.include_router(evaluation.router, prefix="/evaluation", tags=["evaluation"])
api_router.include_router(llm_providers.router, prefix="/llm-providers", tags=["llm-providers"])
api_router.include_router(llm_quota.router, prefix="/llm/quota", tags=["llm-quota"])
api_router.include_router(observability.router, prefix="/observability", tags=["observability"])
api_router.include_router(containers.router, prefix="/containers", tags=["containers"])
api_router.include_router(audit_logs.router, prefix="/audit-logs", tags=["audit-logs"])
api_router.include_router(novels.router, prefix="/novels", tags=["novels"])
