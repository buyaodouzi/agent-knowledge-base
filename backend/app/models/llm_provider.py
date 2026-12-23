"""llm_provider —— 模型接入配置表：对话模型与嵌入模型的接入信息。

为什么落表而不是只放 .env：一个项目通常同时用多个模型（便宜的快模型做意图路由、
贵的强模型做最终回答、独立的嵌入模型做向量化），还要支持在界面上切换默认模型。
放 .env 改一次要重启服务，放表里可以热切换。

安全：api_key_encrypted 存密文（AES，主密钥来自环境变量），绝不存明文；
接口返回给前端时必须脱敏，只回显后 4 位。

注意：换掉某个知识库实际使用的嵌入模型后，必须重建该库的向量索引，
否则新旧向量不在同一空间，相似度计算没有意义。
"""
from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LlmProvider(Base):
    """模型接入配置表：一行一个可用的模型接入点。"""

    __tablename__ = "llm_provider"
    __table_args__ = (
        Index("idx_llm_purpose_default", "purpose", "is_default"),
        {"comment": "模型接入配置表"},
    )

    id: Mapped[int] = mapped_column(BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键")
    purpose: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="用途：1对话模型 2嵌入模型 3重排模型"
    )
    provider: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="厂商：openai / deepseek / qwen / ollama"
    )
    model: Mapped[str] = mapped_column(String(64), nullable=False, comment="模型名，如 deepseek-chat、bge-small-zh-v1.5")
    api_base: Mapped[str | None] = mapped_column(
        String(255), comment="接口地址；本地 Ollama 填 http://127.0.0.1:11434"
    )
    api_key_encrypted: Mapped[str | None] = mapped_column(
        String(512), comment="API Key 的 AES 密文，绝不存明文；本地模型可为空"
    )
    dimension: Mapped[int | None] = mapped_column(
        Integer, comment="向量维度，仅嵌入模型使用；与 chunk.embedding_dim 对应校验"
    )
    temperature: Mapped[float | None] = mapped_column(
        Float, comment="采样温度（对话模型）；NULL=用全局 LLM_TEMPERATURE 默认"
    )
    num_ctx: Mapped[int | None] = mapped_column(
        Integer, comment="上下文长度（对话模型，token 数）；NULL=用全局 LLM_CONTEXT 默认"
    )
    is_default: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("0"), comment="是否为该用途的默认模型：0否 1是"
    )
    enabled: Mapped[int] = mapped_column(
        TINYINT, nullable=False, server_default=text("1"), comment="是否启用：0关闭 1启用"
    )
    remark: Mapped[str | None] = mapped_column(String(255), comment="备注：限流额度、计费方式等")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
        comment="更新时间，由数据库自动刷新",
    )
