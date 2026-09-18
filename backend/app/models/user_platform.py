"""user_platform —— 用户平台信息表：平台侧对该账号的管理状态与活跃统计。

与 user_login 一对一（共用同一个 user_id 作主键），拆出来的理由：
1. 这些列几乎每次登录、每次操作都会更新，单独成表可避免高频行更新反复触碰凭据行；
2. 账号启用 / 禁用 / 锁定 / 注销属于"平台管理"语义，和"用户自己改密码"是两类操作，
   分开后权限可以分得更细（只有平台管理员能改本表）；
3. 注销（软删除）只影响本表，凭据与身份资料的留存策略可以单独决定。

注意：username / email 的唯一约束在各自表上，本表的软删除不会释放它们；
账号注销时若需要释放，必须同时改写 user_login.username 与 user_info.email。

存储配额（已用容量 / 配额上限）不在此表：那类缓存列必须在所有增删路径上正确维护，
漏一处就会数据不一致。存储占用改为按 SUM(document.size) 实时聚合，永不不一致。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserPlatform(Base):
    """平台信息表：一行一个账号的平台状态，与 user_login 同生共死。"""

    __tablename__ = "user_platform"
    __table_args__ = (
        Index("idx_platform_status", "status"),
        Index("idx_platform_last_login", "last_login_at"),
        {"comment": "用户平台信息表（状态与统计）"},
    )

    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        primary_key=True,
        comment="用户 ID，与 user_login.id 一一对应",
    )
    status: Mapped[int] = mapped_column(
        TINYINT,
        nullable=False,
        server_default=text("1"),
        comment="账号状态：1启用 0禁用 2锁定 3已注销，登录时校验",
    )
    login_fail_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="连续登录失败次数，达阈值触发锁定"
    )
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime, comment="锁定截止时间，超时自动解锁"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, comment="上次登录时间")
    last_login_ip: Mapped[str | None] = mapped_column(
        String(45), comment="上次登录 IP，45 字符兼容 IPv6，用于异常登录排查"
    )
    last_active_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="最后活跃时间（含提问、上传等操作），用于活跃度统计与沉默用户清理"
    )
    login_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="累计登录次数，廉价统计列"
    )
    remark: Mapped[str | None] = mapped_column(
        String(255), comment="平台备注：谁开的账号、封禁原因等"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="记录创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="软删除时间（注销时间），NULL 表示账号有效"
    )
