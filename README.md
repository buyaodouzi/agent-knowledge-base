# AI Agent 知识库（本地开发）

本地最小可用的 AI Agent 知识库项目：
**上传文档 → 解析切片 → 向量化 → 语义检索 → 大模型生成带出处的回答**。

## 技术栈
| 层次 | 选型 |
| --- | --- |
| 前端 | Vue 3 + Vite + TypeScript |
| 后端 | Python + FastAPI + SQLAlchemy |
| 数据库 | MySQL 8（元数据 + 会话历史） |
| 模型 | 云端 API 或本地 Ollama（通过 app/llm 统一出口切换） |

## 目录结构
详见 `目录说明.md`。

---

## 快速开始

> **所有命令都在项目根目录 `D:\agent-knowledge-base` 执行，不需要 cd 进子目录。**
> 根目录的 `package.json` 是任务入口，执行 `npm run` 即可列出全部命令。
> 根目录不含任何依赖，**不需要**在根目录执行 `npm install`。

### 一、一次性准备

1. 配置环境变量（复制模板后填写 MySQL 账号与模型密钥）：
   ```powershell
   copy .env.example backend\.env
   ```
2. 安装前端依赖：
   ```powershell
   npm run fe:install
   ```
3. 创建后端虚拟环境并安装依赖：
   ```powershell
   python -m venv backend\.venv
   backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```
4. 确认 MySQL 已启动。本机是系统服务（服务名示例 `MySQL84`）；若装了 Docker 也可用：
   ```powershell
   docker compose -f deploy/docker-compose.yml up -d
   ```

### 二、根目录命令表

| 命令 | 作用 |
| --- | --- |
| `npm run dev` | 启动前端开发服务器（http://localhost:5173） |
| `npm run build` | 构建前端产物到 `frontend/dist` |
| `npm run preview` | 本地预览构建产物 |
| `npm run fe:install` | 安装前端依赖 |
| `npm run db:sql` | 执行手写 DDL 建表：22 张表，每个字段带 `COMMENT` |
| `npm run db:init` | 用 ORM 模型建表，用于校验模型定义与 DDL 是否一致 |
| `npm run start:all` | 一键启动：MySQL 检查 + 后端 uvicorn + 前端 vite |

### 三、初始化数据库

```powershell
npm run db:sql     # 推荐：执行 backend/migrations/sql/001_schema_init.sql
npm run db:init    # 或者走 ORM：等价结构，便于验证模型定义
```

两个命令都要求 `backend\.env` 里的 `MYSQL_*` 已填成真实可用的账号。

### 四、访问地址

| 服务 | 地址 | 备注 |
| --- | --- | --- |
| 前端 | http://localhost:5173 | **必须用 localhost**，dev server 只监听 IPv6 `[::1]`，用 `127.0.0.1` 会连不上 |
| 后端接口文档 | http://127.0.0.1:8000/docs | 需先实现 `app/main.py` 并导出 `app` 对象 |

---

## 当前状态

**已完成**
- 目录骨架（frontend / backend / storage / deploy / scripts / docs）
- 数据库：22 张表的 ORM 模型 + 带字段 `COMMENT` 的建表 DDL + 数据库连接层（`app/core/config.py`、`app/db/base.py`、`app/db/session.py`、`app/db/init_db.py`）
- 前端：可运行的 Vue3 + Vite 骨架（路由、占位页面与组件、`env.d.ts`、`@` 别名），`vue-tsc` 与 `vite build` 均通过

**待实现**
- 接口层（`app/api/v1/` 下的 documents / chat / sessions）
- RAG 链路（`app/rag/`：解析、切片、向量化、检索）
- 模型访问层（`app/llm/`）
- 前端页面业务逻辑（占位组件目前只渲染静态占位文本）
