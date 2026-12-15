# 连接器生态样板（MCP Servers）

两个可直接复制使用的 MCP 服务器样板，用于给助手平台（AI-Platform）的业务 Agent 接上「外部系统」：
代码库（git）和数据库（DB 只读）。这是「代码审查 / NL2SQL / 数据问答」类 Agent 的底座。

- `db-readonly/` — 只读数据库 MCP（NL2SQL / 数据问答）
- `git/` — Git MCP（代码审查 / 代码问答）

## 架构回顾（这两个样板在整个链路里的位置）

```
AI-Platform 助手平台                    agent-knowledge-base 管理后台
┌───────────────────────┐   HTTP    ┌────────────────────────────────┐
│ harness/mcp_tools.py  │ ────────▶ │ api/v1/mcps.py  (/mcps/...)    │
│ （MCP 客户端：拉 tools  │           │ mcp_runtime/host.py           │
│   调 /call）           │           │  （MCP 宿主：stdio 拉进程 /     │
└───────────────────────┘           │   http 连端点，list/call tools）│
                                    │          │                     │
                                    │          │ stdio / streamable-http
                                    │          ▼                     │
                                    │   本目录的 server.py（样板）     │
                                    └────────────────────────────────┘
```

关键点：**助手平台只做 HTTP 客户端**（`harness/mcp_tools.py`），真正的 MCP 协议连接由管理后台的
`mcp_runtime` 完成。样板服务器跑在管理后台能到达的地方（stdio 拉起子进程，或 streamable-http 端点）。

## 工具清单

### db-readonly（只读数据库）

| 工具 | 作用 |
|---|---|
| `list_tables` | 列出当前库所有表名 |
| `describe_table(table)` | 查表结构（列/类型/可空/键/默认值/注释） |
| `run_query(query, limit=100)` | 执行**仅 SELECT** 查询，最多返回 100 行 |

**只读红线**：`run_query` 硬编码拒绝一切写/锁/文件操作——非 SELECT 开头、多语句（`;`）、
INSERT/UPDATE/DELETE/DROP/ALTER/CREATE/TRUNCATE/GRANT/LOAD、`INTO OUTFILE`、`FOR UPDATE`、`LOCK` 等
都会被 `validate_select` 直接抛错，**物理上不可能改数据**。生产建议再用「只授 SELECT 权限」的专用
数据库账号做第二道防线。

### git

| 工具 | 作用 |
|---|---|
| `list_branches` | 列出所有分支 |
| `list_files(path=".")` | 列出目录下已跟踪文件 |
| `read_file(path)` | 读某个已提交文件（HEAD 版本，走 git 对象库，不碰工作区文件系统） |
| `git_log(max_count=20)` | 最近提交历史 |
| `git_diff(commit="HEAD")` | 某次提交的 diff |
| `search_code(keyword)` | 按关键字搜代码 |

全部是只读 git 命令（branch / ls-files / show / log / grep），不暴露任何写命令。

## 本地运行（开发调试）

```bash
# stdio 模式（默认，配合 mcp_runtime 的 stdio 拉进程）
cd db-readonly && MYSQL_HOST=127.0.0.1 MYSQL_PASSWORD=xxx python server.py
cd git && GIT_REPO_DIR=/path/to/repo python server.py

# streamable-http 模式（配合 mcp_runtime 的 http 端点）
cd db-readonly && MCP_TRANSPORT=streamable-http MCP_PORT=8000 python server.py
# 端点 = http://127.0.0.1:8000/mcp
```

依赖：`pip install mcp==1.30.0 pymysql`（版本与 `backend/requirements.txt` 锁定的 MCP SDK 一致）。

## 注册到管理后台

两种方式，对应后台「MCP 管理」的两种录入：

**方式一：上传 zip（stdio，推荐）**

1. 把某个样板目录打成 zip（含 `server.py` + `mcp.json`）：
   ```bash
   cd db-readonly && zip -r ../db-readonly.zip server.py mcp.json
   ```
2. 后台「MCP 管理 → 上传」填名称/版本/简介，上传 zip。
3. 后台会解压到 storage、按 `mcp.json` 设置 `command=python args=["server.py"]` 及 env，
   发布后 `mcp_runtime` 在 `package_dir` 下 `python server.py` 拉起。

**方式二：直接填 URL（http）**

1. 在任意装有依赖 + git/MySQL 可达的机器上以 streamable-http 跑起服务器。
2. 后台「MCP 管理 → 新增」填 `http://<host>:8000/mcp`。

> 注意：stdio 模式下 `GIT_REPO_DIR` 必须是**管理后台容器能访问到的绝对路径**（上传包 env 里改），
> 且容器里要装 git。git 样板若容器内没有 git / 没有仓库，建议用 streamable-http 跑在有 git 的宿主机上。

## 绑到 Agent

1. 后台把 MCP `publish`（发布）。
2. 助手平台创建/编辑 Agent 时，在 `mcp_ids` 里选上该 MCP。
3. 对话时 `harness/mcp_tools.py` 会拉 `GET /mcps/{id}/tools` 构建工具，LLM 按需调
   `POST /mcps/{id}/call`。

## 单测

```bash
# 在装有 mcp==1.30.0 + pymysql 的环境（如管理后台容器）里跑：
pytest mcp-servers/tests/test_mcp_servers.py -q
```

覆盖：`validate_select` 只读校验（接受 SELECT/UNION/LIMIT，拒绝写/多语句/OUTFILE/注释夹带误判）、
`run_query` 限行、git 工具参数组装与截断、以及 FastMCP 工具注册冒烟。

## 扩展你自己的连接器

复制任一样板，改三处即可接新系统（监控/Jira/Wiki…）：
1. `server.py` 顶部 `FastMCP("名字")` + 用 `@mcp.tool()` 包你的只读函数；
2. `mcp.json` 的 `command/args/env`；
3. README 里的工具表。安全原则：**只暴露读操作，写操作从工具层面就不存在**。
