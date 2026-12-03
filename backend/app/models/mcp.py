"""mcp —— MCP 服务器目录表：管理后台「新增（配置）」或「上传第三方（zip）」/发布/卸载。

- 新增（自研）：填 mcp_type（stdio/http）+ command/args/env 或 url，注册一个可运行的 MCP 服务器
- 上传第三方：上传 zip（含 mcp.json 清单或默认 python server.py），存到 storage，助手平台拉取后运行
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Mcp(Base):
    __tablename__ = "mcp"
    __table_args__ = {"comment": "MCP 服务器目录表"}

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="MCP 主键")
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="MCP 名称")
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0", comment="版本号")
    description: Mapped[str | None] = mapped_column(String(255), comment="MCP 简介")
    # 传输方式：stdio（本地拉起子进程）/ http（连接远程端点）
    mcp_type: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'stdio'"), comment="传输：stdio/http")
    # stdio 启动命令与参数、环境变量
    command: Mapped[str | None] = mapped_column(String(255), comment="stdio 启动命令，如 python / npx")
    args: Mapped[list | None] = mapped_column(JSON, comment="命令参数数组")
    env: Mapped[dict | None] = mapped_column(JSON, comment="环境变量")
    # http 端点
    url: Mapped[str | None] = mapped_column(String(512), comment="http/SSE 端点 URL")
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'draft'"), comment="状态：draft草稿/published已发布/uninstalled已卸载"
    )
    uploader_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("user_login.id", ondelete="SET NULL"), comment="上传人 ID"
    )
    storage_path: Mapped[str | None] = mapped_column(
        String(512), comment="上传包目录相对 storage 的路径，如 mcps/1"
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="上传时间"
    )
