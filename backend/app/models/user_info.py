"""user_info —— 用户信息表：身份信息、联系方式与个人资料。

与 user_login 一对一（共用 user_id 作主键）。这里放"描述这个人"的数据，
不含任何密码相关字段，因此可以放心地开放给业务查询与展示（脱敏后）。

身份证相关字段的由来（身份证前 6 位 / 第 7-14 位 / 第 17 位）：
- region_code        前 6 位行政区划码 → 户籍地址（自行解析行政区划表，或由实名认证接口直接回填）
- birth_date         第 7-14 位出生日期；年龄由此实时计算，不落 age 字段
- gender             第 17 位奇数为男、偶数为女
- id_card_valid_* / id_card_issue_authority / id_card_front_url / back_url
                     来自身份证国徽面与扫描件

隐私处理：id_card_no 存 AES 密文（可解密供后台核验），id_card_hash 存 SHA-256
用于唯一性校验 —— 密文无法建唯一索引，唯一性只能靠哈希列。
"""
from datetime import date, datetime

from sqlalchemy import CHAR, Date, DateTime, ForeignKey, JSON, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserInfo(Base):
    """用户信息表：一行一个用户的身份、联系方式与资料偏好。"""

    __tablename__ = "user_info"
    __table_args__ = (
        UniqueConstraint("email", name="uk_info_email"),
        UniqueConstraint("id_card_hash", name="uk_info_id_card_hash"),
        {"comment": "用户信息表（身份、联系方式、资料）"},
    )

    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        ForeignKey("user_login.id", ondelete="CASCADE"),
        primary_key=True,
        comment="用户 ID，与 user_login.id 一一对应",
    )
    nickname: Mapped[str | None] = mapped_column(String(64), comment="界面显示名，可与登录名不同")
    avatar_url: Mapped[str | None] = mapped_column(String(512), comment="头像地址")
    email: Mapped[str | None] = mapped_column(
        String(128), comment="邮箱：可作为备选登录方式、找回密码与通知，唯一"
    )
    email_verified: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="邮箱是否已验证：0否 1是"
    )
    phone: Mapped[str | None] = mapped_column(String(20), comment="手机号：备选登录方式与短信验证")
    phone_verified: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="手机号是否已验证：0否 1是"
    )
    real_name: Mapped[str | None] = mapped_column(String(64), comment="真实姓名，来自身份证")
    gender: Mapped[int | None] = mapped_column(
        TINYINT, comment="性别：0未知 1男 2女，由身份证第 17 位推导（奇男偶女）"
    )
    birth_date: Mapped[date | None] = mapped_column(
        Date, comment="出生日期，取身份证第 7-14 位；年龄由此实时计算，不落 age 字段"
    )
    id_card_no: Mapped[str | None] = mapped_column(String(128), comment="身份证号 AES 密文，绝不存明文")
    id_card_hash: Mapped[str | None] = mapped_column(
        CHAR(64), comment="身份证号 SHA-256，用于唯一性校验（密文无法建唯一索引）"
    )
    region_code: Mapped[str | None] = mapped_column(CHAR(6), comment="户籍行政区划码，取身份证前 6 位")
    registered_address: Mapped[str | None] = mapped_column(
        String(255), comment="户籍地址；由前 6 位行政区划码解析，或由实名认证接口直接回填"
    )
    id_card_issue_authority: Mapped[str | None] = mapped_column(
        String(64), comment="身份证签发机关（国徽面信息）"
    )
    id_card_valid_from: Mapped[date | None] = mapped_column(Date, comment="证件有效期起")
    id_card_valid_to: Mapped[date | None] = mapped_column(
        Date, comment="证件有效期止；长期有效为 NULL"
    )
    id_card_front_url: Mapped[str | None] = mapped_column(String(512), comment="证件人像面照片地址")
    id_card_back_url: Mapped[str | None] = mapped_column(String(512), comment="证件国徽面照片地址")
    real_name_status: Mapped[int] = mapped_column(
        TINYINT,
        nullable=False,
        server_default=text("0"),
        comment="实名状态：0未认证 1待审核 2已认证 3驳回",
    )
    real_name_verified_at: Mapped[datetime | None] = mapped_column(DateTime, comment="实名认证通过时间")
    company: Mapped[str | None] = mapped_column(String(128), comment="所在公司 / 组织")
    job_title: Mapped[str | None] = mapped_column(String(64), comment="职位")
    industry: Mapped[str | None] = mapped_column(String(64), comment="所属行业，用于推荐默认知识库")
    city: Mapped[str | None] = mapped_column(String(64), comment="常驻城市")
    bio: Mapped[str | None] = mapped_column(String(512), comment="个人简介")
    tags: Mapped[list | None] = mapped_column(JSON, comment="兴趣 / 擅长标签数组，用于个性化检索")
    preference: Mapped[dict | None] = mapped_column(
        JSON, comment="偏好设置：回答语言、回答风格、默认知识库 ID 等"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新",
    )
