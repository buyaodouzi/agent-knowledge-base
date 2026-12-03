"""system_config —— 系统配置表：键值对存储（如全局额度池总额度）。"""
from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SystemConfig(Base):
    __tablename__ = "system_config"
    __table_args__ = (
        UniqueConstraint("config_key", name="uk_system_config_key"),
        {"comment": "系统配置表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键"
    )
    config_key: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="配置键，如 llm_total_quota"
    )
    config_value: Mapped[str] = mapped_column(
        String(512), nullable=False, comment="配置值（字符串存储）"
    )
    remark: Mapped[str | None] = mapped_column(String(255), comment="说明")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间",
    )
