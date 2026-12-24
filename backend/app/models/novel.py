"""novel —— 小说创作台账表：项目 + 四本台账（人物/事实/伏笔/章节摘要）。

设计原则（与 RAG 知识库的区别）：
- 台账用「确定性键」检索（project_id + 事实 key / 章号 / 人物名），不用向量相似度；
- 长篇最怕「把『父亲已死』语义召回成『父亲的旧部』」这类硬伤，确定性键可精确唯一；
- 定稿才单向写回台账（废稿不入台账），保证台账里的都是既定事实。

五张表：
- novel_project   小说项目 + 状态机指针（current_stage / current_chapter）
- novel_character 人物库（人设/关系/能力/人物弧线/确定性事实）
- novel_fact      事实台账（世界观/既定剧情，按唯一键读写）
- novel_foreshadow 伏笔台账（埋设/回收）
- novel_chapter   章节 + 摘要台账（正文 + 100~200 字摘要，供后续章节取前情）
"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT, MEDIUMTEXT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class NovelProject(Base):
    """小说项目表：一本书的元信息 + 状态机指针。"""

    __tablename__ = "novel_project"
    __table_args__ = {"comment": "小说项目表（状态机指针 current_stage/current_chapter）"}

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="项目主键"
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="书名")
    genre: Mapped[str | None] = mapped_column(String(64), comment="题材，如 玄幻/都市/科幻/悬疑")
    style_anchor: Mapped[dict | None] = mapped_column(
        JSON, comment="风格锚点：{人称, 文风, 避雷, 核心设定, 语言风格}"
    )
    outline: Mapped[dict | None] = mapped_column(
        JSON, comment="全书规划：{故事核, 因果骨架, 分章目录, 三幕结构}"
    )
    current_stage: Mapped[str] = mapped_column(
        String(16), nullable=False, default="构思", server_default=text("'构思'"),
        comment="8 环节状态机指针：构思/深化构思/人物种子/全书规划/章节框架/初稿/审查/定稿",
    )
    current_chapter: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0"), comment="当前章节号（0=未开始正文）"
    )
    status: Mapped[int] = mapped_column(
        TINYINT, nullable=False, default=1, server_default=text("1"), comment="状态：0=草稿 1=连载中 2=完结"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"), comment="更新时间"
    )


class NovelCharacter(Base):
    """人物库：角色卡 + 人物弧线 + 确定性事实。"""

    __tablename__ = "novel_character"
    __table_args__ = (
        Index("idx_nchar_project", "project_id"),
        {"comment": "小说人物库（角色卡/人设/关系/弧线/确定性事实）"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="人物主键"
    )
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, comment="所属小说项目",
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="角色名")
    aliases: Mapped[list | None] = mapped_column(JSON, comment="别名/曾用名列表")
    personality: Mapped[str | None] = mapped_column(String(1024), comment="性格/人设")
    relationships: Mapped[list | None] = mapped_column(
        JSON, comment="人物关系：[{target, relation, note}]"
    )
    abilities: Mapped[str | None] = mapped_column(String(512), comment="能力/技能/金手指")
    arc: Mapped[str | None] = mapped_column(String(1024), comment="人物弧线（起点→转变→终点）")
    facts: Mapped[dict | None] = mapped_column(JSON, comment="确定性事实：{事实键: 值}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"), comment="更新时间"
    )


class NovelFact(Base):
    """事实台账：世界观/既定剧情，按唯一键读写。"""

    __tablename__ = "novel_fact"
    __table_args__ = (
        Index("idx_nfact_project_key", "project_id", "fact_key", unique=True),
        {"comment": "小说事实台账（确定性键检索，非语义）"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="事实主键"
    )
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, comment="所属小说项目",
    )
    fact_key: Mapped[str] = mapped_column(String(255), nullable=False, comment="唯一事实键，如 father_alive=false")
    value: Mapped[str | None] = mapped_column(String(2048), comment="事实值（确定态）")
    source_chapter: Mapped[int | None] = mapped_column(
        Integer, comment="来源章号（该事实在哪章确立）"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"), comment="更新时间"
    )


class NovelForeshadow(Base):
    """伏笔台账：埋设/回收状态。"""

    __tablename__ = "novel_foreshadow"
    __table_args__ = (
        Index("idx_nfs_project", "project_id"),
        {"comment": "小说伏笔台账（埋设/回收）"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="伏笔主键"
    )
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, comment="所属小说项目",
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="伏笔名")
    form: Mapped[str | None] = mapped_column(String(512), comment="伏笔形式/内容")
    planted_chapter: Mapped[int | None] = mapped_column(Integer, comment="埋设章号")
    status: Mapped[int] = mapped_column(
        TINYINT, nullable=False, default=0, server_default=text("0"), comment="状态：0=埋设 1=已回收"
    )
    recycled_chapter: Mapped[int | None] = mapped_column(Integer, comment="回收章号")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"), comment="更新时间"
    )


class NovelChapter(Base):
    """章节 + 摘要台账：正文 + 100~200 字摘要，供后续章节取前情。"""

    __tablename__ = "novel_chapter"
    __table_args__ = (
        Index("idx_nch_project_no", "project_id", "chapter_no", unique=True),
        {"comment": "小说章节台账（正文 + 摘要）"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="章节主键"
    )
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, comment="所属小说项目",
    )
    chapter_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="章号（从 1 起）")
    title: Mapped[str | None] = mapped_column(String(255), comment="章节标题")
    content: Mapped[str | None] = mapped_column(MEDIUMTEXT, comment="章节正文")
    summary: Mapped[str | None] = mapped_column(String(512), comment="100~200 字摘要（供后续章节取前情）")
    tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0"), comment="本章 token 数（记账用）"
    )
    status: Mapped[int] = mapped_column(
        TINYINT, nullable=False, default=0, server_default=text("0"), comment="状态：0=草稿 1=定稿"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"), comment="更新时间"
    )
