"""agent_tool —— Agent 工具注册表：把"Agent 能调用什么"变成数据而非硬编码。

好处：开关某个工具、给工具配权限、调整描述文字都不用改代码、不用重启。
description 会直接拼进提示词，写不清楚模型就会调错工具 —— 这是 Agent 效果的第一杀手。
require_permission 与 permission.code 对应，实现"低权限用户不能触发写库类工具"。
"""
from datetime import datetime

from sqlalchemy import DateTime, JSON, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AgentTool(Base):
    """工具注册表：一行一个可被 Agent 调用的工具。"""

    __tablename__ = "agent_tool"
    __table_args__ = (
        UniqueConstraint("code", name="uk_agent_tool_code"),
        {"comment": "Agent 工具注册表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    code: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="工具编码：kb_search / sql_query / http_call / calculator"
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="给模型看的函数名，需与代码中注册的实现一致")
    description: Mapped[str | None] = mapped_column(
        String(512), comment="工具说明，直接进提示词；写清什么场景该用它，模型才会正确选择"
    )
    params_schema: Mapped[dict | None] = mapped_column(
        JSON, comment="入参 JSON Schema，既供模型生成参数，也用于调用前校验"
    )
    enabled: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="是否启用：0关闭 1启用，用于灰度或紧急下线"
    )
    require_permission: Mapped[str | None] = mapped_column(
        String(64), comment="调用该工具所需的权限点编码，对应 permission.code；为空表示无需权限"
    )
    tool_type: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'http'"), comment="工具类型：http / expression"
    )
    method: Mapped[str | None] = mapped_column(
        String(8), comment="HTTP 方法 GET/POST（tool_type=http）"
    )
    url: Mapped[str | None] = mapped_column(
        String(512), comment="HTTP 地址，可用 {{参数}} 占位；以 / 开头视为相对管理后台自身（tool_type=http）"
    )
    headers: Mapped[dict | None] = mapped_column(
        JSON, comment="HTTP 请求头，值可用 {{参数}} 占位（tool_type=http）"
    )
    body_template: Mapped[str | None] = mapped_column(
        Text, comment="请求体模板（JSON 或文本），可用 {{参数}} 占位（tool_type=http）"
    )
    expression_template: Mapped[str | None] = mapped_column(
        String(512), comment="表达式模板，可用 {{参数}} 占位（tool_type=expression）"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新",
    )
