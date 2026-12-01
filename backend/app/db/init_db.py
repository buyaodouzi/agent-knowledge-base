"""app/db/init_db.py —— 开发期建表：按 ORM 模型创建全部表（异步版）。

用法：
    cd backend
    python -m app.db.init_db
"""
from __future__ import annotations

import asyncio
import sys

from sqlalchemy import inspect, select

from app.db.base import Base
from app.db.session import async_session_factory, engine

# 关键：必须导入 app.models，模型类才会被注册进 Base.metadata。
import app.models  # noqa: F401


async def create_all(verbose: bool = True) -> list:
    """创建全部表，返回本次新建的表名列表。"""
    def _names(sync_conn) -> set:
        return set(inspect(sync_conn).get_table_names())

    async with engine.begin() as conn:
        before = await conn.run_sync(_names)
        await conn.run_sync(Base.metadata.create_all)
        after = await conn.run_sync(_names)

    created = sorted(after - before)
    if verbose:
        total = len(Base.metadata.tables)
        print(f"ORM 元数据已注册 {total} 张表")
        if created:
            print(f"本次新建 {len(created)} 张：")
            for name in created:
                print(f"  + {name}")
        else:
            print("没有新建表（全部已存在）")
        skipped = sorted(before & set(Base.metadata.tables))
        if skipped:
            print(f"已存在、未改动 {len(skipped)} 张")
    return created


async def seed_defaults(verbose: bool = True) -> None:
    """写入默认权限/角色/用户种子数据（幂等：仅在表为空时写入）。"""
    from app.models import (
        AgentTool,
        Permission,
        Role,
        RolePermission,
        UserCredential,
        UserInfo,
        UserLogin,
        UserPlatform,
        UserRole,
    )
    from app.core.security import hash_password

    async with async_session_factory() as db:
        # 权限种子
        if (await db.execute(select(Permission))).first() is None:
            perm_names = ["用户管理", "角色管理", "权限管理", "Skill 管理", "MCP 管理", "插件管理", "文档管理"]
            for i, name in enumerate(perm_names, 1):
                db.add(Permission(code=f"perm_{i}", name=name, module="admin", action="manage", is_active=1))
            await db.flush()

        # Agent 工具注册表种子
        if (await db.execute(select(AgentTool))).first() is None:
            db.add(
                AgentTool(
                    code="calculator",
                    name="calculator",
                    description="计算一个数学表达式，支持 + - * / // % ** 和括号。",
                    enabled=1,
                )
            )
            db.add(
                AgentTool(
                    code="kb_search",
                    name="kb_search",
                    description="在知识库文档中检索与查询相关的内容，返回相关文档片段及出处。",
                    enabled=1,
                )
            )

        # 角色种子
        if (await db.execute(select(Role))).first() is None:
            admin_role = Role(code="sys_admin", name="管理员", scope=0, is_system=1, is_active=1)
            op_role = Role(code="operator", name="运营", scope=0, is_system=1, is_active=1)
            user_role = Role(code="user", name="普通用户", scope=0, is_system=1, is_active=1)
            db.add_all([admin_role, op_role, user_role])
            await db.flush()
            perms = list((await db.execute(select(Permission).order_by(Permission.id))).scalars())
            for p in perms:  # 管理员：全部权限
                db.add(RolePermission(role_id=admin_role.id, permission_id=p.id))
            for p in perms[3:]:  # 运营：skill/mcp/插件/文档
                db.add(RolePermission(role_id=op_role.id, permission_id=p.id))

        # 用户种子
        if (await db.execute(select(UserLogin))).first() is None:
            admin_role_id = (await db.execute(select(Role.id).where(Role.code == "sys_admin"))).scalar()
            op_role_id = (await db.execute(select(Role.id).where(Role.code == "operator"))).scalar()
            user_role_id = (await db.execute(select(Role.id).where(Role.code == "user"))).scalar()

            seed_users = [
                ("admin", "系统管理员", "admin@example.com", admin_role_id),
                ("zhangsan", "张三", "zhangsan@example.com", op_role_id),
                ("lisi", "李四", "lisi@example.com", user_role_id),
                ("wangwu", "王五", "wangwu@example.com", user_role_id),
            ]
            for uname, nick, email, rid in seed_users:
                u = UserLogin(username=uname, user_type=1)
                db.add(u)
                await db.flush()
                db.add(UserInfo(user_id=u.id, nickname=nick, email=email))
                db.add(UserPlatform(user_id=u.id, status=1))
                db.add(UserRole(user_id=u.id, role_id=rid))
                password = "admin123" if uname == "admin" else "123456"
                db.add(
                    UserCredential(
                        user_id=u.id,
                        password_hash=hash_password(password),
                        password_algo="bcrypt",
                    )
                )

        # 幂等：给缺凭据的存量用户补默认密码
        users_without_cred = (
            await db.execute(
                select(UserLogin).where(
                    ~UserLogin.id.in_(select(UserCredential.user_id))
                )
            )
        ).scalars().all()
        for u in users_without_cred:
            password = "admin123" if u.username == "admin" else "123456"
            db.add(
                UserCredential(
                    user_id=u.id,
                    password_hash=hash_password(password),
                    password_algo="bcrypt",
                )
            )

        await db.commit()

    if verbose:
        print("种子数据已就绪（权限 / 角色 / 用户）")


async def _main() -> int:
    from sqlalchemy import text

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception as exc:
        print(f"[错误] 无法连接数据库：{exc}")
        return 1

    try:
        await create_all()
        await seed_defaults()
    except Exception as exc:
        print(f"[错误] 建表或种子失败：{exc}")
        return 1

    print("完成。")
    return 0


def main() -> int:
    return asyncio.run(_main())


if __name__ == "__main__":
    sys.exit(main())
