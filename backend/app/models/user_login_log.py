"""user_login_log —— 登录日志表：每一次登录尝试都留痕。

用途：
1. 安全审计 —— 谁在什么 IP、什么时间、用什么方式登录。
2. 异常检测 —— 同一账号短时间大量失败 = 正在被撞库。
3. 用户自助 —— "最近登录记录"页面直接读这张表。
注意：登录失败时 user_id 可能为空（账号根本不存在），所以必须冗余记录 username。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserLoginLog(Base):
    """登录日志表：只增不改，量大时按月分表或定期归档。"""

    __tablename__ = "user_login_log"
    __table_args__ = (
        Index("idx_login_user_time", "user_id", "created_at"),
        Index("idx_login_ip_time", "client_ip", "created_at"),
        {"comment": "登录日志表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    user_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="SET NULL"),
        comment="登录用户 ID；账号不存在或未注册时的失败登录为空",
    )
    username: Mapped[str | None] = mapped_column(
        String(64), comment="本次输入的登录名（冗余），用于审计撞库行为"
    )
    login_type: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="登录方式：1密码 2邮箱验证码 3手机验证码"
    )
    success: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否成功：0失败 1成功"
    )
    fail_reason: Mapped[str | None] = mapped_column(
        String(64), comment="失败原因：密码错误 / 账号锁定 / 账号禁用 / 验证码过期"
    )
    client_ip: Mapped[str | None] = mapped_column(String(45), comment="客户端 IP，兼容 IPv6")
    user_agent: Mapped[str | None] = mapped_column(String(255), comment="浏览器 / 客户端 User-Agent")
    device_info: Mapped[str | None] = mapped_column(String(255), comment="设备标识，用于异地登录提醒")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="登录尝试时间"
    )
