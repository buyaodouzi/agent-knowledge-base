"""verify_code —— 验证码表：邮箱 / 短信验证码的签发与校验记录。

设计要点：
1. 存 code_hash 而不是明文验证码，防止库泄露后被直接使用。
2. used 标记防重放：同一验证码只能成功使用一次。
3. send_count 记录同 target+scene 的发送次数，用于限流防刷。
4. expires_at 到期即失效，配合定时任务物理清理过期记录。
"""
from datetime import datetime

from sqlalchemy import CHAR, DateTime, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class VerifyCode(Base):
    """验证码表：注册、登录、找回密码、换绑邮箱共用一个表，靠 scene 区分。"""

    __tablename__ = "verify_code"
    __table_args__ = (
        Index("idx_code_target_scene", "target", "scene", "created_at"),
        {"comment": "邮箱/短信验证码表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    target: Mapped[str] = mapped_column(String(128), nullable=False, comment="接收方：邮箱地址或手机号")
    target_type: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="接收方类型：1邮箱 2手机"
    )
    scene: Mapped[int] = mapped_column(
        TINYINT,
        nullable=False,
        comment="使用场景：1注册 2登录 3找回密码 4换绑邮箱 5换绑手机",
    )
    code_hash: Mapped[str] = mapped_column(
        CHAR(64), nullable=False, comment="验证码的 SHA-256（含随机盐），不存明文"
    )
    used: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否已使用：0未用 1已用，防重放"
    )
    send_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1"), comment="同 target+scene 的发送次数，用于限流"
    )
    verify_fail_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="校验失败次数，超限作废防暴力猜码"
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="过期时间，通常 5-10 分钟")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="签发时间"
    )
