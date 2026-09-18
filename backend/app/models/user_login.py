"""user_login —— 登录信息表：只放登录标识，不放任何密码相关数据。

本表只回答两个问题：这个账号叫什么（username）、它属于哪一类账号（user_type）。
密码哈希、哈希算法、盐等敏感凭据全部移到 user_credential（用户凭据表）单独存放。

为什么把凭据彻底拆出去：
1. 凭据是最高敏感数据，独立成表后可单独加密、单独备份、单独限制访问权限；
2. 登录校验只读 user_credential，业务代码几乎不需要触碰，泄露面更小；
3. 便于扩展：将来接入第三方登录（微信 / 企业微信 / SSO）、API Token、双因素密钥时，
   凭据表可以"一行一种凭据"，账号主体表保持不变。

关于主键：本表 id 就是全局用户 ID，user_platform / user_info / user_credential
以及所有业务表（会话、文档、日志……）统一引用它。账号在注册那一刻创建，因此由本表充当身份锚点。

不存游客：未注册访客不落库，任何需要用户标识的功能都要求先注册。
"""
from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserLogin(Base):
    """登录信息表：一行一个账号，只含登录标识与账号类型。"""

    __tablename__ = "user_login"
    __table_args__ = (
        UniqueConstraint("username", name="uk_login_username"),
        {"comment": "登录信息表（登录标识）"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True,
        comment="用户 ID，全局身份锚点，其他所有表统一引用此列",
    )
    username: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="登录名，唯一；账号注销时改写为 原名#deleted#ID 以释放名字占用",
    )
    user_type: Mapped[int] = mapped_column(
        TINYINT,
        nullable=False,
        server_default=text("1"),
        comment="账号类型：1普通用户 2系统账号（程序调用，不供人登录）",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="账号创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新",
    )

    def __repr__(self) -> str:
        return f"<UserLogin id={self.id} username={self.username!r} type={self.user_type}>"
