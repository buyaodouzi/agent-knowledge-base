# AI Agent 知识库（本地开发）

本地最小可用的 AI Agent 知识库项目：
**上传文档 → 解析切片 → 向量化 → 语义检索 → 大模型生成带出处的回答**。

## 技术栈

| 层次 | 选型 | 说明 |
| --- | --- | --- |
| 前端 | Vue 3 + Vite + TypeScript | 对话页、知识库管理页、文档详情页 |
| 后端 | Python + FastAPI + SQLAlchemy | 接口层 / 服务层 / RAG 核心 / 模型访问层 |
| 数据库 | **MySQL 8.4（Docker 容器）** | 元数据 + 会话历史；原生安装已停用，保留作回退 |
| 向量检索 | 先 MySQL，超规模再切 FAISS / 独立向量库 | 见 `docs/技术选型.md` |
| 模型 | 云端 API 或本地 Ollama | 通过 `app/llm` 统一出口切换 |

## 目录结构

详见 `目录说明.md`。

---

## 快速开始

> **所有命令都在项目根目录 `D:\agent-knowledge-base` 执行，不需要 cd 进子目录。**
> 根目录的 `package.json` 是任务入口，执行 `npm run` 即可列出全部命令。
> 根目录不含任何依赖，**不需要**在根目录执行 `npm install`。

### 一、本机环境（已就绪，此处仅作记录）

| 组件 | 位置 / 版本 |
| --- | --- |
| Python | `D:\Python\Python314`（3.14.7，**未加入 PATH**） |
| 后端虚拟环境 | `backend\.venv`（已装 sqlalchemy / pymysql / pydantic / fastapi / uvicorn 等） |
| Node / npm | `C:\Program Files\nodejs`，前端依赖已装 |
| **Docker 程序目录** | `D:\Docker`（Docker Desktop 4.90.0，约 3.3 GB） |
| **Docker 数据盘（WSL）** | `D:\DockerData\DockerDesktopWSL\` |
| WSL | 2.7.14.0，内核 6.18.33.2，默认版本 2 |
| 数据库 | 容器 `ai-kb-mysql`（镜像 `mysql:8.4`），映射到 3306 |
| 原生 MySQL | 服务 `MySQL84` 已**停止**并改为**手动启动**（数据保留在 `D:\MySQL84\Data`，仅作回退） |

> ⚠️ Python 没进 PATH，直接调后端脚本请用全路径 `backend\.venv\Scripts\python.exe`。
> 根目录的 npm 脚本已经封装好这一步，平时用 `npm run` 即可。

### 二、启动数据库（Docker 容器）

**本机 Docker Desktop 设为「手动启动」，所以每次开机后要按下面两步走。**

```powershell
# 第 1 步：启动 Docker Desktop（重启电脑后必须先做，否则引擎连不上）
docker desktop start          # 等价：npm run docker:start

# 第 2 步：启动容器 MySQL（根目录有 docker-compose.yaml，无需 -f）
docker compose up -d          # 等价：npm run db:up
docker compose ps             # 应显示 ai-kb-mysql  Up (healthy)
```

日常操作：

```powershell
docker compose ps                    # 查看状态
docker compose logs -f --tail 50     # 跟踪日志
docker compose restart mysql         # 重启容器
docker compose down                  # 停止并删除容器（数据卷保留）
```

> 容器配置了 `restart: unless-stopped`，所以只要 Docker Desktop 一起来，MySQL 会自动跟着启动。

容器参数**与 `backend\.env` 完全一致**，所以项目开箱即用，不需要额外改配置：

| 项 | 值 |
| --- | --- |
| 容器名 | `ai-kb-mysql` |
| 镜像 | `mysql:8.4`（与本机原生 8.4.11 版本对齐，互相导入导出无兼容问题） |
| 端口映射 | `3306:3306` |
| root 密码 | `root_change_me` |
| 业务账号 | `kb_user` / `change_me`（对 `agent_kb` 有全部权限） |
| 数据库 | `agent_kb` |
| 数据卷 | `deploy_ai_kb_mysql`（物理文件在 `D:\DockerData\DockerDesktopWSL` 内，**不占 C 盘**） |

> ⚠️ **3306 端口同时只能有一个占用者**。原生 MySQL 已停止服务并设为手动启动，端口让给容器使用。
> 万一需要临时启动原生实例（例如导出旧数据），先停容器再起服务：
> `docker compose stop` → `Start-Service MySQL84`（管理员）→ 用完 `Stop-Service MySQL84` → `docker compose start`。

### 三、根目录命令表

> `npm run` 只是封装，**下表第二列是它实际执行的原始命令** —— 不想用 npm 时可直接照抄。
> 与 Docker 相关的有 9 条；`dev:*` 这 4 条是**前端 dev server 管理**（让终端不被占住、并能清理孤儿进程）；
> `dev` / `build` / `preview` / `fe:install` 是纯前端构建命令，**没有 docker 等价形式**（前端按设计跑在宿主机，只有 MySQL 容器化）。

| npm 命令 | 对应的原始命令 | 作用 |
| --- | --- | --- |
| `npm run docker:start` | `docker desktop start` | 启动 Docker Desktop（手动启动模式，**重启电脑后必须先执行**） |
| `npm run docker:stop` | `docker desktop stop` | 关闭 Docker Desktop |
| `npm run db:up` | `docker compose up -d` | 启动容器 MySQL（不存在则创建） |
| `npm run db:ps` | `docker compose ps` | 查看容器状态与端口映射（应显示 `healthy`） |
| `npm run db:logs` | `docker compose logs -f --tail 50` | 实时跟踪容器日志 |
| `npm run db:down` | `docker compose down` | 停止并删除容器（**保留数据卷**，注意没有 `-v`） |
| `npm run db:sql` | `docker exec -i ai-kb-mysql mysql ... < 001_schema_init.sql`（完整写法见下） | 执行手写 DDL 建表：22 张表，每个字段带 `COMMENT` |
| `npm run db:init` | 同 `db:sql`（两者建出的结构等价，只是路径不同：一个走 ORM 元数据） | 用 ORM 模型建表，用于校验模型定义与 DDL 是否一致 |
| `npm run start:all` | `docker compose up -d` + `uvicorn app.main:app` + `npm run dev`（由 `deploy\start-dev.ps1` 串联） | 一键启动：MySQL 检查 + 后端 uvicorn + 前端 vite |
| `npm run dev` | `cd frontend && npm run dev` | 启动前端开发服务器（http://localhost:5173） |
| `npm run dev:window` | `deploy\dev-server.ps1 -Action start` | **独立窗口**启动前端，原终端立即释放（推荐） |
| `npm run dev:hidden` | `deploy\dev-server.ps1 -Action hidden` | 隐藏窗口后台启动，日志写入 `storage\logs\vite.log` |
| `npm run dev:stop` | `deploy\dev-server.ps1 -Action stop` | 按端口（5173-5185）停止，可清理孤儿进程 |
| `npm run dev:status` | `deploy\dev-server.ps1 -Action status` | 查看是否在跑、PID、端口、日志时间 |
| `npm run build` | `cd frontend && npm run build` | 构建前端产物到 `frontend/dist` |
| `npm run preview` | `cd frontend && npm run preview` | 本地预览构建产物 |
| `npm run fe:install` | `cd frontend && npm install` | 安装前端依赖 |

**前端 dev server 的 4 条管理命令**（解决"启动后终端被占住"和"Ctrl+C 退不掉留下孤儿进程"）：

| 命令 | 作用 | 说明 |
| --- | --- | --- |
| `npm run dev:window` | 在**独立窗口**启动，原终端立即释放 | 日常开发首选，关掉那个窗口即停止 |
| `npm run dev:hidden` | **隐藏窗口后台**启动 | 日志写 `storage\logs\vite.log`；看不到实时输出 |
| `npm run dev:stop` | 按端口 5173-5185 停止 dev server | 停后台实例，或清理 Ctrl+C 残留的孤儿进程 |
| `npm run dev:status` | 查看运行状态、PID、端口、日志时间 | 不确定"到底起没起"时用 |

> 为什么需要它们：`npm run dev` 是**常驻前台进程**，会一直占住终端（这是 Vite 的设计，属正常）；
> 而 Windows 上 `npm` 有时不把 Ctrl+C 转发给子进程，node 会变成**孤儿进程** ——
> 终端看着空了，但 5173 还被占着，下次启动就自动跳到 5174。用 `dev:window` + `dev:stop` 可以完全避开。
**`db:sql` 的完整 docker 等价写法**（不经过 Python 脚本，直接在容器里建表）：

```powershell
# 1) 建库（DDL 文件里不含 CREATE DATABASE，需要先建）
docker exec ai-kb-mysql mysql -uroot -proot_change_me -e "CREATE DATABASE IF NOT EXISTS agent_kb DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 2) 执行建表 DDL（必须把库名 agent_kb 作为参数传给客户端，否则报 No database selected）
cmd /c "docker exec -i ai-kb-mysql mysql -uroot -proot_change_me --default-character-set=utf8mb4 agent_kb < backend\migrations\sql\001_schema_init.sql"

# 3) 验证：应输出 22
docker exec ai-kb-mysql mysql -ukb_user -pchange_me -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='agent_kb';"
```

> 两者的区别：`npm run db:sql` 走 `scripts/init_db.py`（用 `backend\.env` 里的 `kb_user` 连接、自动建库、逐条执行并汇总结果，出错会给中文提示），
> 上面的 docker 写法更"裸"，适合快速排查。**日常用 `npm run db:sql` 即可。**

### 四、初始化数据库

数据库结构**已经建好并验证通过**（22 张表 / 234 个字段 100% 带 COMMENT / 31 个外键）。
在新环境或需要重建时执行：

```powershell
npm run db:sql     # 推荐：执行 backend/migrations/sql/001_schema_init.sql（带字段中文注释）
npm run db:init    # 或者走 ORM 模型建表（等价结构，用于验证模型定义）
```

### 五、访问地址

| 服务 | 地址 | 备注 |
| --- | --- | --- |
| 前端 | http://localhost:5173 | **必须用 localhost**：dev server 只监听 IPv6 `[::1]`，用 `127.0.0.1` 连不上 |
| 后端接口文档 | http://127.0.0.1:8000/docs | 需先实现 `app/main.py` 并导出 `app` 对象 |
| MySQL | `127.0.0.1:3306` | 容器映射到宿主机，直接用客户端连即可 |

---

## Docker 命令速查（本项目常用）

> 以下命令**全部在项目根目录执行**。`docker compose` 会自动读取根目录的 `docker-compose.yaml`。

### 6.1 Docker Desktop 引擎

```powershell
docker desktop start        # 启动 Docker Desktop（重启电脑后必做）
docker desktop stop         # 关闭
docker desktop restart      # 重启（改了 daemon.json / 加速源后用）
docker desktop status       # 查看引擎状态
docker version              # 客户端 + 引擎版本（引擎没起来时只显示 Client）
docker info                 # 引擎详情，含镜像加速源、存储驱动、数据目录
```

### 6.2 容器 MySQL 生命周期

```powershell
docker compose up -d                    # 启动（容器不存在则创建）
docker compose ps                       # 查看状态与端口映射
docker compose ps -a                    # 含已停止的容器
docker compose logs -f --tail 50        # 实时日志
docker compose logs mysql --since 10m   # 看最近 10 分钟日志
docker compose restart mysql            # 重启容器
docker compose stop                     # 停止容器（保留容器与数据）
docker compose start                    # 启动已停止的容器
docker compose down                     # 停止并删除容器（数据卷保留）
docker compose up -d --force-recreate   # 强制重建容器
docker compose config                   # 校验配置解析（不需要连引擎）
docker compose top                      # 查看容器内进程
```

> ⚠️ **绝对不要执行 `docker compose down -v`** —— 那个 `-v` 会连**数据卷一起删除**，
> `agent_kb` 的 22 张表就真的没了。

### 6.3 进入容器与连接数据库

```powershell
# 进容器里的 shell
docker exec -it ai-kb-mysql bash

# 用业务账号直接进 MySQL 交互式客户端
docker exec -it ai-kb-mysql mysql -ukb_user -pchange_me agent_kb

# 用 root 执行单条 SQL
docker exec ai-kb-mysql mysql -uroot -proot_change_me -e "SHOW DATABASES;"
```

### 6.4 常用查询（一条命令看结果）

```powershell
# 表数量（应为 22）
docker exec ai-kb-mysql mysql -ukb_user -pchange_me -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='agent_kb';"

# 表清单
docker exec ai-kb-mysql mysql -ukb_user -pchange_me -N -e "SELECT table_name FROM information_schema.tables WHERE table_schema='agent_kb' ORDER BY table_name;"

# 字段用途注释（本项目的"字段说明"直接存在库里，这里就是查看入口）
docker exec ai-kb-mysql mysql -ukb_user -pchange_me --default-character-set=utf8mb4 -e "SELECT column_name, column_comment FROM information_schema.columns WHERE table_schema='agent_kb' AND table_name='user_credential';"

# 各表行数概览
docker exec ai-kb-mysql mysql -ukb_user -pchange_me -e "SELECT table_name, table_rows FROM information_schema.tables WHERE table_schema='agent_kb' ORDER BY table_name;"

# 外键数量（应为 31）
docker exec ai-kb-mysql mysql -ukb_user -pchange_me -N -e "SELECT COUNT(*) FROM information_schema.table_constraints WHERE table_schema='agent_kb' AND constraint_type='FOREIGN KEY';"

# 容器内 MySQL 版本与字符集
docker exec ai-kb-mysql mysql -uroot -proot_change_me -e "SELECT VERSION(); SHOW VARIABLES LIKE 'character_set_server'; SHOW VARIABLES LIKE 'collation_server';"
```

> 提示：Windows 终端里中文字段注释可能显示成 `??????`，那是**终端编码问题**，库里的注释是好的。
> 加 `--default-character-set=utf8mb4` 或用支持 UTF-8 的客户端查看即可。

### 6.5 备份与恢复

```powershell
# 备份 agent_kb 到 D 盘（PowerShell 的 > 会写成 UTF-16，这里必须用 cmd 重定向）
cmd /c "docker exec ai-kb-mysql mysqldump -uroot -proot_change_me --default-character-set=utf8mb4 --databases agent_kb > D:\MySQLBackup\agent_kb.sql"

# 恢复
cmd /c "docker exec -i ai-kb-mysql mysql -uroot -proot_change_me --default-character-set=utf8mb4 < D:\MySQLBackup\agent_kb.sql"

# 只导出结构（不含数据）
cmd /c "docker exec ai-kb-mysql mysqldump -uroot -proot_change_me --no-data --databases agent_kb > D:\MySQLBackup\agent_kb_schema.sql"
```

### 6.6 镜像与数据卷

```powershell
docker images                                  # 本地镜像列表
docker volume ls                               # 数据卷列表（本项目应只有 deploy_ai_kb_mysql）
docker volume inspect deploy_ai_kb_mysql       # 卷详情
docker system df                               # 磁盘占用总览（镜像/容器/卷各占多少）
docker system df -v                            # 明细
```

### 6.7 清理（谨慎）

```powershell
docker system prune            # 清理已停止的容器、未使用的网络、悬空镜像（安全）
docker image prune -a          # 清理所有未被容器使用的镜像（会删掉 hello-world 等）
docker builder prune           # 清理构建缓存
# 不要用 -a --volumes 组合：会把数据卷一并删除
```

---

## Docker 使用备忘

### 为什么根目录还有一个 docker-compose.yaml

容器 MySQL 的真实定义**只有一份**，在 `deploy/docker-compose.yml`。但 Docker Compose 只在**当前目录**查找配置文件
（只认 `compose.yaml` / `compose.yml` / `docker-compose.yaml` / `docker-compose.yml` 这四个名字），
所以在项目根目录直接执行会失败：

```
PS D:\agent-knowledge-base> docker compose ps
no configuration file provided: not found
```

本项目约定「所有命令都在根目录执行」（根目录那个 `package.json` 也是为此而加），因此根目录额外放了一份入口文件：

```yaml
name: deploy                          # ← 这一行必须有
include:
  - path: deploy/docker-compose.yml
```

两个设计取舍：

| 做法 | 原因 |
| --- | --- |
| 用 `include` 引入，而不是把服务定义复制一份 | 服务定义只保留一处，避免"改了 `deploy/` 下那份、忘了根目录这份"，两边不一致最难查 |
| **必须显式写 `name: deploy`** | Compose 默认用「项目目录名」当项目名。原来用 `-f deploy/docker-compose.yml` 时项目目录是 `deploy`，项目名即 `deploy`，数据卷名是 `deploy_ai_kb_mysql`。若不写 `name`，在根目录执行时项目名会变成 `agent-knowledge-base`，卷名随之变成 `agent-knowledge-base_ai_kb_mysql` —— Docker 会把它当成**另一个项目**并**新建一个空卷**，于是 `agent_kb` 里的 22 张表"看不见"了（数据其实还在旧卷里，但极容易误判成数据丢失）。 |

验证是否正常：

```powershell
docker compose config | Select-String 'name:|ai_kb_mysql'   # 应看到 name: deploy 与 ai_kb_mysql（不需要连引擎）
docker volume ls                                            # 只应有一个 deploy_ai_kb_mysql，不应出现 agent-knowledge-base_*
docker compose ps                                           # 应显示 ai-kb-mysql，证明连的是同一个项目
```

> 另一种做法是不加这个文件，改用 `npm run db:ps` 这类封装脚本（`package.json` 里已内置路径）。
> 两种都行 —— 加根目录 compose 文件的好处是**原生 `docker compose` 命令也能直接用**，不限于 npm 脚本。

### 镜像加速（必须配置）

本机网络实测 `registry-1.docker.io`（Docker Hub）**不可达**（超时 / 连接重置），
因此已在 `%USERPROFILE%\.docker\daemon.json` 配置国内加速源：

```json
{
  "builder": { "gc": { "defaultKeepStorage": "20GB", "enabled": true } },
  "experimental": false,
  "registry-mirrors": [
    "https://docker.1panel.live",
    "https://docker.m.daocloud.io",
    "https://docker.1ms.run"
  ]
}
```

改完需要重启 Docker Desktop 生效：`docker desktop restart`；用
`docker info` 可以看到 `Registry Mirrors` 段确认已加载。

> 这类公共加速站**会失效、会换域名**。如果某天 `docker pull` 又开始超时，先来这里换源。

### 磁盘落点（全部在 D 盘）

| 内容 | 路径 |
| --- | --- |
| ① 程序文件 | `D:\Docker` |
| ② WSL 数据盘（镜像/容器/卷） | `D:\DockerData\DockerDesktopWSL\disk\docker_data.vhdx` |
| ③ WSL 系统盘（docker-desktop 发行版） | `D:\DockerData\DockerDesktopWSL\main\ext4.vhdx` |

想再改位置：Docker Desktop → Settings → Resources → Advanced → **Disk image location**。

> 已知 GUI 小问题：选完文件夹后**输入框可能不刷新显示**，但操作其实已经生效
> （会写入 `%APPDATA%\Docker\settings-store.json` 的 `CustomWslDistroDir`，并在重启时自动迁移数据）。
> 判断是否成功看两处：该配置文件里有没有 `CustomWslDistroDir`，以及 `D:\DockerData` 里有没有出现 `DockerDesktopWSL` 目录。

### 常见问题

| 现象 | 原因与处理 |
| --- | --- |
| `docker compose ps` 报 `no configuration file provided` | 不在项目根目录，或根目录的 `docker-compose.yaml` 被删了；也可改用 `docker compose -f deploy/docker-compose.yml ps` |
| `docker` 命令报 `permission denied ... npipe://` | 引擎没启动（先 `docker desktop start`），或当前登录会话尚未纳入 `docker-users` 组（注销重登一次） |
| `docker pull` 超时 / `ECONNRESET` | Docker Hub 被墙，检查加速源配置（见上） |
| `Docker Desktop is unable to start`，日志含 `WSL update required` | WSL 版本过旧。需要 **WSL 2.7+**（`wsl --version` 能输出版本号即正常），旧版收件箱 WSL 不支持该参数 |
| `wsl --update` 长时间无反应 | 它从 Microsoft Store 下载，慢属正常；`--web-download` 走 GitHub，本机不可达，通常无效 |
| 容器起不来且日志提示端口占用 | 3306 被原生 MySQL 占用，`Stop-Service MySQL84` 或改 compose 端口 |
| 开机后连不上数据库 | Docker Desktop 是手动启动的，先 `docker desktop start`（容器会自动跟着起来） |

---

## 当前状态

**已完成**

- 目录骨架（frontend / backend / storage / deploy / scripts / docs）
- **数据库层已跑通**：22 张表的 ORM 模型 + 带字段 `COMMENT` 的建表 DDL + 连接层
  （`app/core/config.py`、`app/db/base.py`、`app/db/session.py`、`app/db/init_db.py`）
  - 已在容器 MySQL 8.4 中实际建表并验证：**22 张表 / 234 字段全带注释 / 31 外键**
- **Docker 环境已就绪**：程序与数据盘全部落在 D 盘，镜像加速可用，`hello-world` 验证通过
- 前端：可运行的 Vue3 + Vite 骨架（路由、占位页面与组件、`env.d.ts`、`@` 别名），`vue-tsc` 与 `vite build` 均通过

**待实现**

- 接口层（`app/api/v1/` 下的 documents / chat / sessions）
- RAG 链路（`app/rag/`：解析、切片、向量化、检索）
- 模型访问层（`app/llm/`）
- 前端页面业务逻辑（占位组件目前只渲染静态占位文本）
- 权限初始化数据（`role` / `permission` / `role_permission` 的 seed 脚本，蓝图见 `docs/权限矩阵.md`）
