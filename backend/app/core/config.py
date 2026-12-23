"""app/core/config.py —— 应用配置：从 backend/.env 读取，暴露全局 Settings 单例。

为什么要有这一层：数据库地址、模型密钥、存储路径如果散落在各处 import os.environ，
改一处就会漏一处。所有环境相关配置统一在这里声明、校验、集中读取。

其他模块的正确用法：
    from app.core.config import settings
    settings.database_url
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# app/core/config.py -> 上溯三级是 backend 目录，再上一级是项目根目录
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    """全部配置项。字段名与 .env 中的大写变量一一对应（大小写不敏感）。"""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # .env 里多出来的键不报错，方便临时加变量
    )

    # ---------- 应用 ----------
    app_name: str = "ai-knowledge-base"
    app_env: str = "dev"
    api_prefix: str = "/api/v1"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    # ---------- 鉴权 ----------
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # 默认 24 小时
    service_api_key: str = ""  # 服务间调用密钥（AI Platform 转发时携带）
    # 危险操作（Skill/MCP 等）的固定用户名白名单：除了 sys_admin 角色外，
    # 额外放行的「固定用户」口径（如某个专属运维账号）。
    privileged_usernames: list[str] = []

    # ---------- MySQL ----------
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "kb_user"
    mysql_password: str = "change_me"
    mysql_db: str = "agent_kb"
    db_echo: bool = False  # 置 True 会打印每条 SQL，排查问题时很有用

    # ---------- 大模型 ----------
    llm_provider: str = "deepseek"
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    llm_temperature: float = 0.2
    llm_max_tokens: int = 2048
    # 本地 Ollama 对话模型的上下文长度（num_ctx，token 数）；>0 时透传到请求体，
    # 云端 OpenAI 兼容模型忽略该字段。Ollama 默认 2048，32B 模型可调大到 8192/32768。
    llm_context: int = 2048
    # 模型 API Key 落库加密用的 Fernet 主密钥（urlsafe base64 的 32 字节）；
    # 为空时从 JWT_SECRET 派生（仅开发环境可用，生产必须显式配置）。
    llm_key_master_key: str = ""

    # ---------- 嵌入模型 ----------
    # provider 可选值：ollama（本地 Ollama）/ api（云端 OpenAI 兼容接口）/ local（本地 sentence-transformers）
    embedding_provider: str = "api"
    embedding_model: str = "text-embedding-v4"
    embedding_dim: int = 1024
    embedding_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    embedding_api_key: str = ""
    embedding_batch_size: int = 16
    embedding_timeout: float = 60.0
    embedding_query_instruction: str = ""

    # ---------- 向量库（Qdrant）----------
    qdrant_host: str = "127.0.0.1"
    qdrant_port: int = 6333
    qdrant_collection: str = "admin_documents"

    # ---------- 重排序（阿里云 qwen3-rerank，原生 DashScope 端点）----------
    rerank_model: str = "qwen3-rerank"
    rerank_base_url: str = "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
    retrieve_top_n: int = 20  # 向量召回候选数
    rerank_top_n: int = 5  # 重排序后返回数
    # 重排策略：api=阿里云 qwen3-rerank 交叉编码器 / llm=大模型打分精排（LLM-as-reranker）
    rerank_mode: str = "api"

    # ---------- 多模态（图片 OCR，qwen-vl-ocr 兼容模式）----------
    vision_model: str = "qwen-vl-ocr"
    vision_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    vision_api_key: str = ""  # 为空时回退 embedding_api_key

    # ---------- 检索与切片 ----------
    retrieve_top_k: int = 5
    retrieve_score_threshold: float = 0.3
    chunk_size: int = 500
    chunk_overlap: int = 50
    # 切片策略：recursive（固定长度递归切分）| semantic（按句向量相似度语义切分）
    chunk_strategy: str = "semantic"
    # 语义切分阈值：相邻句余弦相似度低于该值则视为语义边界
    semantic_threshold: float = 0.5
    # 混合检索：dense（纯向量）| sparse（纯 BM25 关键词）| hybrid（RRF 融合，默认）
    retrieve_mode: str = "hybrid"
    # RRF 融合常数 k（越大排名权重越平滑）
    rrf_k: int = 60
    # 查询增强：是否启用 LLM 查询改写（多路召回融合）
    retrieve_query_rewrite: bool = False
    # 查询增强：是否启用 HyDE 假设文档嵌入（用假设文档向量替代 query 向量做 dense 检索）
    retrieve_hyde: bool = False
    # GraphRAG：是否启用图谱增强检索（命中实体后召回关联文档切片）
    graph_retrieval_enabled: bool = False
    # GraphRAG：图谱召回命中后返回的最大切片数
    graph_retrieval_top_k: int = 3
    # 父文档检索（Parent Document Retriever）：小块索引、父块回填完整上下文
    parent_chunk_enabled: bool = True
    # 父文档检索：每 N 个相邻小块合并成一个父块
    parent_chunk_children: int = 4

    # ---------- 存储 ----------
    storage_dir: str = "../storage"
    max_upload_mb: int = 50

    # ---------- 容器管理（助手平台 K8s 模型 A，经 ai-router 代理）----------
    # 是否在后台启用「容器管理」菜单与接口；默认关闭（生产未切流前保持关闭）
    container_mgmt_enabled: bool = False
    # ai-router 管理面地址（K8s 模型 A 的轻量网关），空=未接入集群
    ai_router_url: str = ""
    # 管理面密钥，须与 ai-router 侧 ADMIN_API_KEY 保持一致；空=鉴权失败
    ai_router_api_key: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def database_url(self) -> str:
        """SQLAlchemy 连接串。

        密码必须做 URL 编码：若密码里含 @ : / # 等字符，不编码会导致连接串被解析错，
        报出的错还往往是"主机解析失败"，很难定位。
        """
        pwd = quote_plus(self.mysql_password)
        return (
            f"mysql+aiomysql://{self.mysql_user}:{pwd}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )

    @property
    def storage_path(self) -> Path:
        """存储根目录绝对路径。.env 里写的是相对 backend 的路径，这里统一解析成绝对路径。"""
        p = Path(self.storage_dir)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def is_dev(self) -> bool:
        """是否开发环境，用于决定是否放开调试开关（如 SQL 回显、错误堆栈）。"""
        return self.app_env.lower() in {"dev", "local", "development"}

    @model_validator(mode="after")
    def _validate_prod_secrets(self) -> "Settings":
        """生产环境强制校验 JWT 密钥非默认值，防止弱密钥上线（可伪造任意管理员 token）。"""
        if self.is_dev:
            return self
        if self.jwt_secret in {"", "change-me-in-production"}:
            raise ValueError(
                "生产环境禁止使用默认 JWT 密钥，请在 .env 中配置 JWT_SECRET"
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """带缓存，避免每次调用都重新解析 .env。

    测试中需要重读配置时调用 get_settings.cache_clear()。
    """
    return Settings()


# 全局单例：其他模块直接 from app.core.config import settings
settings = get_settings()
