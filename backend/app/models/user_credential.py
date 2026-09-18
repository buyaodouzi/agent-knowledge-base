"""user_credential —— 用户凭据表：密码哈希与哈希策略，与 user_login 一对一。

为什么单独一张表：
1. 这是全库最敏感的数据，独立存放才能单独加密、单独备份、单独限制访问权限；
2. 每次登录读它、改密写它，与"账号标识"分离后访问路径清晰可控；
3. 扩展性好：将来加第三方登录绑定、API Token、双因素密钥，只需在本表加行加列，
   账号主体表（user_login）完全不用动。

关于"密码算法后期能否更改"——能，机制是 rehash on login：
本表用 password_algo 记录每个账号当前使用哪种算法。登录时按该列校验；
校验通过后若发现算法不是当前标准（或 bcrypt cost 需要提高），就用新算法重新哈希并写回，
同时更新 password_algo 与 password_updated_at。用户无感知，逐账号渐进升级，
既不用停机，也不用全员重置。
前提：password_hash 必须留足长度（VARCHAR(255)，argon2id 输出约 96 字符），
绝不能按 bcrypt 的固定 60 字符写死，否则将来换算法就要改表。

关于盐：bcrypt / argon2id 的盐内嵌在哈希串中，salt 列留空；
只有改用 PBKDF2 这类需要外部盐的算法时才写入本列。

安全红线：绝不存明文密码；不用 MD5 / SHA1 / 单次 SHA256（可被彩虹表与 GPU 暴破）；
日志与接口返回中禁止出现密码或哈希。
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserCredential(Base):
    """用户凭据表：一行一个账号的密码凭据，与 user_login 一一对应。"""

    __tablename__ = "user_credential"
    __table_args__ = (
        {"comment": "用户凭据表（密码哈希与策略）"},
    )

    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        primary_key=True,
        comment="用户 ID，与 user_login.id 一一对应",
    )
    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        comment="密码哈希值，绝不存明文；系统账号（纯程序调用）可为空。长度留 255 以便换 argon2",
    )
    password_algo: Mapped[str | None] = mapped_column(
        String(20),
        comment="当前哈希算法(bcrypt/argon2id/pbkdf2)，登录时据此校验并决定是否触发渐进升级",
    )
    salt: Mapped[str | None] = mapped_column(
        String(64), comment="盐，仅 PBKDF2 等方案使用；bcrypt/argon2 盐内嵌，此列为空"
    )
    password_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="上次改密时间，支撑密码过期策略与安全审计"
    )
    must_change_password: Mapped[int] = mapped_column(
        TINYINT,
        nullable=False,
        server_default=text("0"),
        comment="强制改密标记：管理员重置或首次下发初始密码后为 1，用户改密后清零",
    )
    last_change_type: Mapped[int | None] = mapped_column(
        TINYINT, comment="最近一次凭据变更方式：1首次设置 2用户自助修改 3管理员重置 4算法渐进升级"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="凭据创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新；等价于凭据最后变更时间",
    )
