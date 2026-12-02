"""skill —— Skill 目录表：管理后台上传/发布/卸载，发布后助手平台可显示、可被 Agent 调用。

最小闭环（L1）：
- 上传 = 元数据（name/version/description/parameters）+ 一个 Python 实现文件（main.py）
- 实现契约：定义 run(**params) -> str；主入口从 stdin 读 JSON 参数、print 结果
- 运行时：助手平台把「已发布」的 skill 动态注册为 Agent 工具，调用时由本服务
  在子进程（含超时）里执行该文件并回传 stdout。
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Skill(Base):
    __tablename__ = "skill"
    __table_args__ = {"comment": "Skill 目录表"}

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="Skill 主键")
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="Skill 名称")
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0", comment="版本号")
    description: Mapped[str | None] = mapped_column(String(255), comment="Skill 简介（给用户看）")
    # 参数 JSON Schema：描述 run() 的入参，供助手平台构建 Agent 工具的参数签名
    parameters: Mapped[dict | None] = mapped_column(JSON, comment="run() 参数 JSON Schema，供 Agent 生成工具参数")
    # 入口函数名，默认 run；保留字段便于未来支持多入口
    entrypoint: Mapped[str] = mapped_column(String(64), nullable=False, server_default=text("'run'"), comment="入口函数名，默认 run")
    # 类型：code（可执行 Python）/ prompt（SKILL.md 指令型）
    skill_type: Mapped[str] = mapped_column(String(16), nullable=False, server_default=text("'code'"), comment="类型：code可执行/prompt指令型")
    # 入口文件名（包目录内），如 main.py / entry.py；指令型为 None
    entry_file: Mapped[str | None] = mapped_column(String(128), comment="入口文件名，如 main.py；指令型为 None")
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'draft'"), comment="状态：draft草稿/published已发布/uninstalled已卸载"
    )
    uploader_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("user_login.id", ondelete="SET NULL"), comment="上传人 ID"
    )
    storage_path: Mapped[str | None] = mapped_column(
        String(512), comment="包目录相对 storage 的路径，如 skills/1"
    )
    # 发布前冒烟测试配置：{"params": {...}, "expect": {"type": "contains|equals", "value": "..."}}
    smoke_test: Mapped[dict | None] = mapped_column(JSON, comment="发布前冒烟测试：params + 可选 expect")
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="上传时间"
    )
