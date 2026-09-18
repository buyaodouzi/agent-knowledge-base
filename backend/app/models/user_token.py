"""user_token —— 登录令牌表：刷新令牌与访问令牌的持久化记录。

为什么需要这张表（JWT 本身是无状态的）：
1. 登出 / 踢下线要能立即失效 —— 无状态 JWT 做不到，必须落库记录状态。
2. 要支持"查看我的登录设备"与多端登录管理。
3. 只存令牌的 SHA-256，不存原文：库泄露也无法直接冒用。
"""
from datetime import datetime

from sqlalchemy import CHAR, DateTime, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserToken(Base):
    """登录令牌表：一行一次登录会话（一个设备一条）。"""

    __tablename__ = "user_token"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uk_token_hash"),
        Index("idx_token_user", "user_id", "is_revoked"),
        {"comment": "登录令牌表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        nullable=False,
        comment="令牌所属用户 ID",
    )
    token_hash: Mapped[str] = mapped_column(
        CHAR(64), nullable=False, comment="令牌的 SHA-256，只存哈希不存原文"
    )
    token_type: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("2"), comment="令牌类型：1访问令牌 2刷新令牌"
    )
    device_info: Mapped[str | None] = mapped_column(String(255), comment="设备标识，支撑登录设备列表")
    client_ip: Mapped[str | None] = mapped_column(String(45), comment="签发令牌时的客户端 IP")
    user_agent: Mapped[str | None] = mapped_column(String(255), comment="浏览器 / 客户端 User-Agent")
    issued_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="签发时间"
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="过期时间，过期即失效")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, comment="失效时间：登出或踢下线时写入")
    is_revoked: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否已失效：0有效 1已失效"
    )
