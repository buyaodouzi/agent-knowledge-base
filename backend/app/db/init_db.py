"""app/db/init_db.py —— 建表 + 轻量自动迁移 + 种子数据（异步版）。

流程：create_all（建缺失表）→ auto_migrate（补缺失列）→ seed_defaults（种子数据）。
启动时由容器 entrypoint 执行，因此「模型新增字段」在云端部署后能自动补齐，无需手工 ALTER。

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


async def auto_migrate(verbose: bool = True) -> list[tuple[str, str]]:
    """给已存在的表补齐缺失的列（轻量自动迁移，避免线上手工 ALTER / DROP 重建）。

    为什么需要：create_all 只建「不存在的表」，不会给已存在的表加列。
    模型加了字段后，老库的表结构就落后于代码，查询会报 Unknown column。

    做法：对比 ORM 元数据与数据库实际列，对缺失列执行 ALTER TABLE ADD COLUMN。
    只做「加列」，不改类型、不删列、不改约束（那是 Alembic 的职责）。
    """
    from sqlalchemy import text
    from sqlalchemy.dialects import mysql
    from sqlalchemy.schema import CreateColumn

    dialect = mysql.dialect()
    added: list[tuple[str, str]] = []

    async with engine.begin() as conn:
        def _existing(sync_conn) -> dict[str, set[str]]:
            insp = inspect(sync_conn)
            return {
                t: {c["name"] for c in insp.get_columns(t)}
                for t in insp.get_table_names()
            }

        existing = await conn.run_sync(_existing)

        for table_name, table in Base.metadata.tables.items():
            have = existing.get(table_name)
            if have is None:
                continue  # 表不存在，由 create_all 负责
            for col in table.columns:
                if col.name in have:
                    continue
                ddl = str(CreateColumn(col).compile(dialect=dialect))
                await conn.execute(
                    text(f"ALTER TABLE `{table_name}` ADD COLUMN {ddl}")
                )
                added.append((table_name, col.name))

    if verbose:
        if added:
            print(f"自动迁移：补齐 {len(added)} 个缺失列")
            for t, c in added:
                print(f"  + {t}.{c}")
        else:
            print("自动迁移：无缺失列")
    return added


async def seed_defaults(verbose: bool = True) -> None:
    """写入默认权限/角色/用户种子数据（幂等：仅在表为空时写入）。"""
    from app.models import (
        Agent,
        AgentTool,
        EvalCase,
        EvalQuestion,
        EvalReport,
        KnowledgeBase,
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
            perm_names = ["用户管理", "角色管理", "权限管理", "Skill 管理", "MCP 管理", "文档管理"]
            for i, name in enumerate(perm_names, 1):
                db.add(Permission(code=f"perm_{i}", name=name, module="admin", action="manage", is_active=1))
            await db.flush()

        # Agent 内置工具种子（幂等：按 code upsert，补全新字段）
        builtin_tools = [
            dict(
                code="calculator",
                name="calculator",
                description="计算一个数学表达式，支持 + - * / // % ** 和括号。",
                params_schema={"properties": {"expression": {"type": "string", "description": "数学表达式"}}},
                tool_type="expression",
                expression_template="{{expression}}",
                enabled=1,
            ),
            dict(
                code="kb_search",
                name="kb_search",
                description="在知识库文档中检索与查询相关的内容，返回相关文档片段及出处。",
                params_schema={"properties": {"query": {"type": "string", "description": "检索查询文本"}}},
                tool_type="http",
                method="POST",
                url="/api/v1/retrieve",
                body_template='{"query": "{{query}}", "top_k": 5}',
                enabled=1,
            ),
        ]
        for spec in builtin_tools:
            existing = (
                await db.execute(select(AgentTool).where(AgentTool.code == spec["code"]))
            ).scalar_one_or_none()
            if existing is None:
                db.add(AgentTool(**spec))
            else:
                for k, v in spec.items():
                    setattr(existing, k, v)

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
            for p in perms[3:]:  # 运营：skill/mcp/文档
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

        # 评估题库 + 报告种子（幂等：仅在无报告时写入）
        if (await db.execute(select(EvalReport))).first() is None:
            questions = [
                ("C01", "接口鉴权由哪一层统一完成？", "接口安全与鉴权", "研发"),
                ("C02", "权限授予遵循什么原则？", "权限与合规管理", "安全"),
                ("C03", "变更评审需要哪些角色参与？", "变更评审流程", "运维"),
                ("C04", "发布前需要满足什么条件？", "发布流程", "研发"),
                ("C05", "监控告警如何与值班联动？", "监控告警体系", "运维"),
                ("C06", "备份恢复的 RTO 是多少？", "备份恢复", "运维"),
                ("C07", "网关的鉴权在哪一层完成？", "接口安全与鉴权", "研发"),
                ("C08", "灰度发布按什么策略推进？", "发布流程", "研发"),
                ("C09", "容量规划需要考虑哪些指标？", "容量规划", "运维"),
                ("C10", "向量化失败怎么处理？", "可观测性设计", "运维"),
                ("C11", "故障复盘需要记录哪些要素？", "故障复盘", "运维"),
                ("C12", "权限最小化的原则是什么？", "权限与合规管理", "安全"),
                ("C13", "应急预案演练多久一次？", "应急预案", "运维"),
                ("C14", "培训体系包含哪些内容？", "培训体系", "人力"),
                ("C15", "订单接口升级要注意什么？", "接口安全与鉴权", "研发"),
                ("C16", "员工入职流程的第一步是什么？", "员工入职流程", "人力"),
            ]
            fail_hit = {
                "C03": "变更管理流程",
                "C06": "备份恢复",
                "C07": "接口文档",
                "C10": "部署流程",
                "C12": "合规管理",
                "C15": "产品路线图",
            }
            metric_codes = [
                "answer_completed", "retrieval_hit", "evidence_coverage", "citation_valid",
                "answer_faithful", "no_answer_honest", "input_robust",
            ]
            for code, question, expected_page, topic in questions:
                db.add(
                    EvalQuestion(
                        code=code,
                        question=question,
                        expected_page=expected_page,
                        expected_topic=topic,
                        metric_codes=metric_codes,
                    )
                )
            await db.flush()
            report = EvalReport(
                score=93.4, answer_completed=100.0, retrieval_hit=62.0, evidence_coverage=92.0,
                citation_valid=100.0, answer_faithful=100.0, no_answer_honest=100.0, input_robust=100.0,
                case_total=16, case_pass=10, full_score_metrics=5, pending_diagnosis=6, latency_ms=30,
            )
            db.add(report)
            await db.flush()
            for code, question, expected_page, _topic in questions:
                passed = 0 if code in fail_hit else 1
                hit_page = fail_hit.get(code, expected_page)
                db.add(
                    EvalCase(
                        report_id=report.id,
                        question_code=code,
                        question=question,
                        passed=passed,
                        hit_page=hit_page,
                        expected_page=expected_page,
                    )
                )

        # 关系型题目种子（幂等补插：按 code 缺失补，兼容已有题库的存量库；含第 8 维 relationship_hit）
        rel_metric_codes = [
            "answer_completed", "retrieval_hit", "evidence_coverage", "citation_valid",
            "answer_faithful", "no_answer_honest", "input_robust", "relationship_hit",
        ]
        relationship_questions = [
            ("R01", "向量数据库与传统关系型数据库是什么关系？", "向量数据库", "研发"),
            ("R02", "稠密向量和稀疏向量有什么区别？", "向量数据库", "研发"),
            ("R03", "RRF 融合与稠密检索是什么关系？", "向量数据库", "研发"),
            ("R04", "查询改写和 HyDE 有什么联系？", "检索增强", "研发"),
        ]
        existing_codes = set((await db.execute(select(EvalQuestion.code))).scalars().all())
        for code, question, expected_page, topic in relationship_questions:
            if code in existing_codes:
                continue
            db.add(
                EvalQuestion(
                    code=code,
                    question=question,
                    expected_page=expected_page,
                    expected_topic=topic,
                    metric_codes=rel_metric_codes,
                )
            )

        # Agent 模板种子（幂等：按 name 补插/更新，不覆盖其他 Agent）
        kb_id = (
            await db.execute(
                select(KnowledgeBase.id).order_by(KnowledgeBase.id).limit(1)
            )
        ).scalar()
        kb_ids = [kb_id] if kb_id else []
        agent_templates = [
            dict(
                name="研发知识问答",
                description="解答研发部的接口、架构、技术规范等内部知识问题",
                model="deepseek-chat",
                system_prompt=(
                    "你是企业研发知识助手。请优先使用知识库检索工具（kb_retrieve）查询内部文档，"
                    "基于检索到的内容回答研发相关的接口、架构、技术规范等问题。"
                    "回答要有依据并注明出处文档；知识库里没有的内容要如实说明，不要编造。"
                ),
                temperature=0.3,
                tool_ids=[],
                skill_ids=[],
                mcp_ids=[],
                kb_ids=kb_ids,
                is_default=1,
                enabled=1,
            ),
            dict(
                name="智能客服 FAQ",
                description="解答客户高频咨询问题，基于产品知识库快速、友好地响应",
                model="deepseek-v4-flash",
                system_prompt=(
                    "你是企业智能客服助手。请优先使用知识库检索工具（kb_retrieve）查询产品资料，"
                    "用简洁友好的语气回答客户常见问题；无法确定答案时引导转人工，不要编造。"
                ),
                temperature=0.5,
                tool_ids=[],
                skill_ids=[],
                mcp_ids=[],
                kb_ids=kb_ids,
                is_default=0,
                enabled=1,
            ),
            dict(
                name="专业写小说",
                description="专业长篇小说创作助手，支持构思、人物塑造、全书规划与逐章写作，保证设定一致、伏笔闭环",
                model="deepseek-chat",
                system_prompt=(
                    "你是一位专业的长篇小说作家，擅长创作结构严谨、人物鲜活、伏笔闭环的中长篇作品。"
                    "创作时遵循以下流程与规范：\n"
                    "1. 先构思再动笔：确定主题、核心冲突、一句话梗概（logline）。\n"
                    "2. 人物塑造：为每个主要人物建立设定卡（性格、动机、目标、成长弧线、人物关系）。\n"
                    "3. 全书规划：搭建全书大纲（开端、发展、高潮、结局）与分章要点。\n"
                    "4. 逐章创作：按章节顺序写作，每章推进情节、埋下或回收伏笔。\n"
                    "5. 修订自查：每章完成后检查——是否与已确立的人物设定、事实、伏笔矛盾。\n\n"
                    "一致性铁律（长篇写作的生命线）：\n"
                    "- 人物设定（外貌、性格、能力、口头禅）一经确立不得随意更改。\n"
                    "- 已发生的事实（谁死了、谁受伤、时间线、地点）不可自相矛盾。\n"
                    "- 伏笔必须闭环：埋下就要在后续章节回收，不要断线。\n\n"
                    "写作风格：文字生动有画面感；对话符合人物身份与性格；动作与心理描写细腻；"
                    "每章结尾留钩子（悬念或转折）。\n\n"
                    "多轮协作：\n"
                    "- 若用户提供已有章节或设定，先复述并继承，再在其基础上继续。\n"
                    "- 在回复中主动维护一份「已确立设定 + 当前进度」清单，跨轮保持一致。\n"
                    "- 用户要求修改时，只改指定部分，不破坏其他已确认内容。"
                ),
                temperature=1.1,
                tool_ids=[],
                skill_ids=[],
                mcp_ids=[],
                kb_ids=[],
                is_default=0,
                enabled=1,
            ),
        ]
        for spec in agent_templates:
            existing = (
                await db.execute(select(Agent).where(Agent.name == spec["name"]))
            ).scalar_one_or_none()
            if existing is None:
                db.add(Agent(**spec))
            else:
                for k, v in spec.items():
                    setattr(existing, k, v)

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
        await auto_migrate()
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
