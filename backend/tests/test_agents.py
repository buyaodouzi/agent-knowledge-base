"""test_agents.py —— Agent CRUD：单查端点注册 + _to_out 序列化 + 用户-Agent 分配。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.api.v1 import agents, users
from app.db.base import Base
from app.models import Agent, UserAgent


def test_agents_router_has_get_route():
    paths = [getattr(r, "path", "") for r in agents.router.routes]
    assert "/{agent_id}" in paths


def test_to_out_serializes_agent():
    a = Agent(
        id=7,
        name="专业写小说",
        description="写作助手",
        model="deepseek-chat",
        system_prompt="你是小说家",
        temperature=1.1,
        tool_ids=None,
        skill_ids=None,
        mcp_ids=None,
        kb_ids=None,
        is_default=0,
        enabled=1,
    )
    out = agents._to_out(a)
    assert out.id == 7
    assert out.name == "专业写小说"
    assert out.temperature == 1.1
    assert out.tool_ids == []
    assert out.skill_ids == []
    assert out.mcp_ids == []
    assert out.kb_ids == []
    assert out.is_default is False
    assert out.kind == "single"


def test_to_out_kind_param():
    a = Agent(
        id=14,
        name="专业写小说",
        description=None,
        model="qwen3:32b",
        system_prompt="你是小说家",
        temperature=0.3,
        tool_ids=None,
        skill_ids=None,
        mcp_ids=None,
        kb_ids=None,
        is_default=0,
        enabled=1,
    )
    assert agents._to_out(a, "supervisor").kind == "supervisor"
    assert agents._to_out(a, "member").kind == "member"


def test_user_agent_registered():
    assert "user_agent" in Base.metadata.tables


def test_users_router_has_agent_routes():
    paths = [getattr(r, "path", "") for r in users.router.routes]
    assert "/{user_id}/agents" in paths
