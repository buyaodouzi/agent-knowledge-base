"""mcp —— MCP 服务器目录表：管理后台上传/发布/卸载，发布后助手平台可显示。"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, text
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
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'draft'"), comment="状态：draft草稿/published已发布/uninstalled已卸载"
    )
    uploader_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("user_login.id", ondelete="SET NULL"), comment="上传人 ID"
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="上传时间"
    )
