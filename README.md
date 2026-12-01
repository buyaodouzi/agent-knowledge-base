# Agent Knowledge Base（管理后台）

仿 DeepSeek Harness 的多租户「管理后台」：负责**用户 / 权限 / Skill / MCP / 插件 / RAG 文档 / 知识库**的上传、发布与管理，并作为 RAG 检索问答的**数据权威源**。

> 本系统与 [AI Platform](https://github.com/buyaodouzi/ai-platform)（助手平台）配套使用：**本系统负责「上传 / 发布 / 管理」，助手平台负责「展示 / 使用」**。

## 技术栈

| 层次 | 选型 |
| --- | --- |
| 前端 | Vue 3 + TypeScript + Vite + Element Plus + Pinia + Vue Router |
| 后端 | Python + FastAPI + SQLAlchemy 2.0（**异步** aiomysql） |
| 数据库 | MySQL 8.4（agent_kb 库，22 张表） |
| 向量库 | Qdrant（collection `admin_documents`，与助手平台共享） |
| 向量化 | 阿里云 DashScope `text-embedding-v4`（1024 维） |
| 重排序 | 阿里云 DashScope `qwen3-rerank` |
| RAG 链路 | pypdf / python-docx 解析 + LangChain 递归切分 + Qdrant |
| 鉴权 | bcrypt 密码哈希 + PyJWT 令牌 |

## 系统架构

```
┌──────────────────────┐   HTTP 转发   ┌─────────────┐
│ agent-knowledge-base │ ◄──────────── │  AI Platform │
│   （管理后台）         │              │  （助手平台） │
│                      │              │              │
│  登录（JWT）          │  目录 API     │  Skill/MCP   │
│  用户/角色/权限管理    │ ────────────► │  插件广场     │
│  Skill/MCP/插件管理    │              │  RAG 问答     │
│  RAG 文档/知识库管理   │              │              │
└──────────┬───────────┘              └──────┬───────┘
           │                                  │
           │        共享 Qdrant（admin_documents）
           └───────────────┬──────────────────┘
                           ▼
              RAG 检索问答：向量召回 → qwen3-rerank 重排序 → 带引用回答
```

**数据权威源在本系统**：
- Skill/MCP/插件目录：`skill` / `mcp` / `plugin` 表（上传 → 发布 → 助手平台可见）
- RAG 文档：`document` / `chunk` 表 + Qdrant 向量（上传 → 助手平台检索问答）
- 工具注册表：`agent_tool` 表（启用/禁用工具，助手平台动态加载）

## 功能清单

| 模块 | 说明 |
| --- | --- |
| 登录 | JWT 鉴权（bcrypt 密码哈希），默认 `admin / admin123` |
| 用户管理 | 查询、启用/禁用、更改角色（账号/名称/邮箱/角色） |
| 权限管理 | 角色管理（查询/新增/启用禁用/删除/编辑）+ 权限管理（查询/新增/启用禁用） |
| Skill 管理 | 上传（草稿）→ 发布 → 卸载 → 删除 |
| MCP 管理 | 同上 |
| 插件管理 | 同上 |
| RAG 文档管理 | 上传 → 解析 → 切分 → 向量化 → 入库；列表 / 删除 |
| 知识库管理 | 多知识库 CRUD（文档归属 + 文档数统计） |
| RAG 检索问答 | `POST /retrieve`：向量召回 top20 → qwen3-rerank 精排 top5 → 返回切片+文档名+分数 |
| 工具注册表 | `agent_tool` 表 + `GET /tools`（助手平台动态加载工具） |

## 快速开始（Docker 一键部署）

```bash
cd D:\agent-knowledge-base
copy .env.example .env        # 按需修改端口 / 密钥（含 DASHSCOPE_API_KEY）

docker compose up -d --build
```

> 首次启动时，后端容器自动执行 `python -m app.db.init_db`：建表 + 写入种子数据（权限/角色/用户/工具注册表），幂等可重复执行。

启动完成后：

| 服务 | 地址 | 说明 |
| --- | --- | --- |
| 前端 | http://127.0.0.1:8083 | 管理后台界面 |
| 后端 Swagger | http://127.0.0.1:8001/docs | FastAPI 接口文档 |
| MySQL | 127.0.0.1:3306 | 容器 `ai-kb-mysql` |

### 默认账号

| 账号 | 密码 | 角色 |
| --- | --- | --- |
| `admin` | `admin123` | 管理员 |
| `zhangsan` | `123456` | 运营 |
| `lisi` | `123456` | 普通用户 |
| `wangwu` | `123456` | 普通用户 |

## 目录结构

```
agent-knowledge-base/
├── deploy/docker-compose.yml # mysql + backend + frontend
├── backend/
│   ├── app/
│   │   ├── api/v1/           # auth / users / roles / permissions /
│   │   │                     # skills / mcps / plugins / documents /
│   │   │                     # knowledge-bases / retrieve / tools
│   │   ├── models/           # 22 张表（user_login / role / permission /
│   │   │                     # skill / mcp / plugin / document / chunk /
│   │   │                     # knowledge_base / agent_tool ...）
│   │   ├── rag/              # RAG 链路
│   │   │   ├── loader/       #   pypdf / docx / text 解析
│   │   │   ├── splitter/     #   递归字符切分
│   │   │   ├── embedding/    #   阿里云 text-embedding-v4（异步）
│   │   │   ├── vectorstore/  #   Qdrant（query_points）
│   │   │   ├── rerank.py     #   阿里云 qwen3-rerank
│   │   │   └── pipeline.py   #   解析→切分 流水线
│   │   ├── core/             # 配置 / 数据库（异步）/ 安全（JWT+bcrypt）
│   │   └── db/               # session（async engine）/ init_db（建表+种子）
│   └── requirements.txt
└── frontend/
    └── src/
        ├── views/            # Login / 用户 / 权限 / Skill / MCP / 插件 /
        │                     # RAG 文档 / 知识库管理
        ├── stores/           # auth / admin（Pinia）
        └── api/              # http（带 token 拦截器）/ admin / auth
```

## 关键接口

| 方法 | 路径 | 说明 | 鉴权 |
| --- | --- | --- | --- |
| POST | `/api/v1/auth/login` | 登录（返回 JWT） | 否 |
| GET | `/api/v1/users` | 用户列表（账号/名称/邮箱/角色） | 是 |
| PATCH | `/api/v1/users/{id}/roles` | 更改用户角色 | 是 |
| GET/POST/DELETE | `/api/v1/roles` | 角色管理 | 是 |
| GET/POST | `/api/v1/permissions` | 权限管理 | 是 |
| GET/POST | `/api/v1/skills` | Skill 目录（上传/发布/卸载） | 是 |
| GET/POST/DELETE | `/api/v1/documents` | RAG 文档（上传→向量化） | 是 |
| POST | `/api/v1/retrieve` | RAG 检索（召回+重排序） | 是 |
| GET/POST/DELETE | `/api/v1/knowledge-bases` | 知识库管理 | 是 |
| GET | `/api/v1/tools` | 工具注册表（助手平台读取） | 是 |

> 「鉴权」支持 JWT（管理后台登录）与 `service_api_key`（助手平台服务间调用）两种方式。

## RAG 检索问答链路

```
POST /retrieve {query}
  → query 向量化（text-embedding-v4）
  → Qdrant 向量召回 top 20
  → qwen3-rerank 重排序精排 top 5
  → 返回 [{content, document_name, chunk_index, score}]
```

助手平台对话中，Agent 调用 `kb_search` 工具 → 转发到本接口 → 得到带文档名的切片 → LLM 生成带引用回答。

## 环境变量（backend/.env）

| 变量 | 说明 |
| --- | --- |
| `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DB` | 数据库连接 |
| `EMBEDDING_PROVIDER` / `EMBEDDING_MODEL` / `EMBEDDING_API_KEY` | 向量化（默认 text-embedding-v4） |
| `QDRANT_HOST` / `QDRANT_PORT` / `QDRANT_COLLECTION` | 向量库（默认 admin_documents） |
| `RERANK_MODEL` | 重排序（默认 qwen3-rerank） |
| `JWT_SECRET` / `JWT_EXPIRE_MINUTES` | JWT 令牌 |
| `SERVICE_API_KEY` | 服务间密钥（助手平台转发鉴权） |
