"""app/models/novel.py —— 小说创作台账（「专业写小说」Agent 记忆层，6 张表）。

设计依据：docs/专业写小说Agent设计文档.md §5.1（故事世界图谱）。
核心纪律落点：
- 确定性键：novel_fact(fact_key) / novel_chapter(chapter_no) / novel_character(name) 均与
  project_id 组成唯一键，装配层等值直查，不依赖语义召回（纪律⑧）。
- 分层不污染：novel_fact.fact_type（0=世界事实/1=角色私有信念/2=假设分支）+
  belief_status（0=已确认/1=假设）状态位（纪律③）。
- 证据接地：novel_fact.source_span 记录「第 N 章·文本区间」来源（纪律②）。
- 归属与防越权：novel_project.platform_user_id 绑定助手平台用户，用户侧只读接口按它过滤
  （评审缺口 G1）。
- 指针持久化：novel_project.current_stage/current_chapter 由状态机程序裁决迁移（纪律⑨）。
- 主模型按书锁定：novel_project.main_model（纪律⑬）。
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.dialects.mysql import BIGINT, MEDIUMTEXT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class NovelProject(Base):
    """小说项目：故事世界主表，状态机指针与归属都挂在这里。"""

    __tablename__ = "novel_project"
    __table_args__ = ({"comment": "小说项目（故事世界主表，状态机指针+归属）"},)

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="书名")
    genre: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="题材")
    theme: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="主题")
    style_anchor: Mapped[str | None] = mapped_column(Text, nullable=True, comment="文风锚点（永不压缩的锚点之一）")
    platform_user_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), nullable=True, index=True,
        comment="助手平台用户 id（归属/防越权过滤，G1）",
    )
    current_stage: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'构思'"), comment="状态机指针（8 环节名）"
    )
    current_chapter: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="章指针（0=尚未开始写章）"
    )
    main_model: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="按书锁定的主模型（纪律13）")
    review_model: Mapped[str | None] = mapped_column(
        String(64), nullable=True,
        comment="审查环节临时异模型（纪律13：仅审查允许；空=用主模型）",
    )
    status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True), nullable=False, server_default=text("1"), comment="1=创作中 0=已完结"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )


class NovelCharacter(Base):
    """人物卡：name 是确定性键；relations 存确定性关系行；belief_note 承载私有信念轻量形态。"""

    __tablename__ = "novel_character"
    __table_args__ = (
        Index("uq_novel_character_project_name", "project_id", "name", unique=True),
        {"comment": "小说人物卡（确定性键：name）"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, index=True, comment="所属小说项目",
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="确定性键：人物名")
    role: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="主角/配角/龙套")
    goal: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="目标")
    obstacle: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="障碍")
    arc: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="人物弧线")
    personality: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="性格")
    relations: Mapped[Any | None] = mapped_column(JSON, nullable=True, comment="确定性关系行（如「宿敌（仇敌）：灭门之仇」）")
    belief_note: Mapped[str | None] = mapped_column(Text, nullable=True, comment="认知备注（角色私有信念的轻量承载）")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )


class NovelFact(Base):
    """事实节点：世界事实 / 角色私有信念 / 假设分支 分层不污染的关键表。"""

    __tablename__ = "novel_fact"
    __table_args__ = (
        Index("uq_novel_fact_project_key", "project_id", "fact_key", unique=True),
        {"comment": "小说事实节点（世界事实/私有信念/假设分支，证据接地）"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, index=True, comment="所属小说项目",
    )
    fact_key: Mapped[str] = mapped_column(String(255), nullable=False, comment="确定性键（等值直查）")
    content: Mapped[str] = mapped_column(Text, nullable=False, comment="事实内容（全书规划等长 JSON 也存这里）")
    fact_type: Mapped[int] = mapped_column(
        TINYINT(unsigned=True), nullable=False, server_default=text("0"),
        comment="0=世界事实 1=角色私有信念 2=假设分支",
    )
    source_character_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_character.id", ondelete="SET NULL"),
        nullable=True, comment="fact_type=1 时指向持有该信念的角色",
    )
    source_span: Mapped[str | None] = mapped_column(String(64), nullable=True, comment="证据接地：来源「第 N 章·文本区间」")
    belief_status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True), nullable=False, server_default=text("0"),
        comment="0=已确认 1=假设（状态位）",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )


class NovelForeshadow(Base):
    """伏笔台账：status=0 即「开放线索」视图。"""

    __tablename__ = "novel_foreshadow"
    __table_args__ = ({"comment": "小说伏笔台账（开放线索视图 = status=0）"},)

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, index=True, comment="所属小说项目",
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False, comment="伏笔名（确定性键）")
    content: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="伏笔内容")
    planted_chapter: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="埋设章号"
    )
    status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True), nullable=False, server_default=text("0"),
        comment="0=未回收（开放线索） 1=已回收",
    )
    recycled_chapter: Mapped[int | None] = mapped_column(Integer, nullable=True, comment="回收章号")
    recycled_note: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="回收方式")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )


class NovelChapter(Base):
    """章节台账：chapter_no 确定性键；content 定稿才 status=1。"""

    __tablename__ = "novel_chapter"
    __table_args__ = (
        Index("uq_novel_chapter_project_no", "project_id", "chapter_no", unique=True),
        {"comment": "小说章节台账（确定性键：chapter_no）"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, index=True, comment="所属小说项目",
    )
    chapter_no: Mapped[int] = mapped_column(Integer, nullable=False, comment="章号")
    title: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="章节标题")
    outline: Mapped[Any | None] = mapped_column(JSON, nullable=True, comment="章节框架产物（看点/戏眼/四元组）")
    content: Mapped[str | None] = mapped_column(MEDIUMTEXT, nullable=True, comment="正文（初稿/定稿）")
    review_note: Mapped[Any | None] = mapped_column(JSON, nullable=True, comment="审查问题清单")
    summary: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="一句话梗概（分级压缩用）")
    tokens: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"), comment="正文字数")
    emotion_value: Mapped[int | None] = mapped_column(
        Integer, nullable=True, comment="本章情感值 -5(压抑)..+5(高扬)（定稿环产出，情感弧线用）"
    )
    revision_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), comment="返修重写次数（打回重写上限制）"
    )
    status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True), nullable=False, server_default=text("0"), comment="0=草稿 1=定稿"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"),
        onupdate=text("CURRENT_TIMESTAMP"),
    )


class NovelBranch(Base):
    """假设分支存档：分叉点 + 已采用走向 + 未采用走向。"""

    __tablename__ = "novel_branch"
    __table_args__ = ({"comment": "小说假设分支存档（分叉点/已采用/未采用走向）"},)

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), ForeignKey("novel_project.id", ondelete="CASCADE"),
        nullable=False, index=True, comment="所属小说项目",
    )
    decision_point: Mapped[str] = mapped_column(String(255), nullable=False, comment="分叉点")
    chosen: Mapped[str | None] = mapped_column(String(512), nullable=True, comment="已采用走向")
    alternatives: Mapped[Any | None] = mapped_column(JSON, nullable=True, comment="未采用走向存档")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
