"""agent —— Agent 配置表：一个 Agent = 模型 + 系统提示词 + 内置工具/skill/mcp/知识库 组合。"""
from datetime import datetime

from sqlalchemy import DateTime, Float, JSON, String, Text, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Agent(Base):
    __tablename__ = "agent"
    __table_args__ = {"comment": "Agent 配置表"}

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="Agent 名称")
    description: Mapped[str | None] = mapped_column(String(255), comment="简介")
    model: Mapped[str] = mapped_column(String(128), nullable=False, comment="使用的模型名，对应 llm_provider.model")
    system_prompt: Mapped[str | None] = mapped_column(Text, comment="系统提示词")
    temperature: Mapped[float] = mapped_column(Float, nullable=False, server_default=text("0.7"), comment="温度")
    tool_ids: Mapped[list | None] = mapped_column(JSON, comment="内置工具 id 列表（agent_tool.id）")
    skill_ids: Mapped[list | None] = mapped_column(JSON, comment="Skill id 列表")
    mcp_ids: Mapped[list | None] = mapped_column(JSON, comment="MCP id 列表")
    kb_ids: Mapped[list | None] = mapped_column(JSON, comment="知识库 id 列表")
    is_default: Mapped[int] = mapped_column(TINYINT, nullable=False, server_default=text("0"), comment="是否默认：1是 0否")
    enabled: Mapped[int] = mapped_column(TINYINT, nullable=False, server_default=text("1"), comment="是否启用：1是 0否")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"), comment="更新时间"
    )
