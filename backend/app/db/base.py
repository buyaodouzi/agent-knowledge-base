"""app/db/base.py —— ORM 声明式基类（SQLAlchemy 2.0 风格）。

所有模型都继承 Base，Base.metadata 汇总全库表结构，建表与 Alembic 迁移都以它为唯一来源。

关键前提：模型类必须被"导入执行"才会注册进 metadata —— 见 app/models/__init__.py。
漏导入不会报错，但那张表就是不会被创建，这是这类项目最常见的低级事故。

用法：
    from app.db.base import Base
    class Xxx(Base):
        __tablename__ = "xxx"
"""
from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# 约束命名规范：让数据库里的索引、唯一键、外键名字可预测。
# 好处是 Alembic 自动生成迁移时能稳定识别约束，不会因为名字随机而反复产生 drop/create 噪音。
# 注意：模型里已显式命名的约束（如 UniqueConstraint(name="uk_login_username")、
# Index(name="idx_xxx")）不受影响，本规范只作用于未命名的约束与索引。
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """全库模型基类。

    DeclarativeBase 是 SQLAlchemy 2.0 的写法（旧写法是 declarative_base()），
    它自带类型推导，配合 Mapped[...] 注解能让 IDE 正确推断字段类型。
    """

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
