konweldge-Ai基础设施层  提供agent运行环境，sidecar代理，服务发展，数据网关
所用框架 / 技术栈 / 架构方式
1. 整体架构方式
本项目是一个 前后端分离 + 微服务 的全栈 AI 助手平台，核心基于 OpenClaw 框架（一个 AI 代理网关框架）构建。用户可以通过浏览器创建并访问运行在 Kubernetes 上的 AI 助手 Pod，每个 Pod 内部集成了多种 AI 运行时引擎。
架构总体分为以下层次：
用户浏览器  ↓Nginx 网关（统一入口，按路径路由）  ├── Vue 3 前端（静态页面）  ├── FastAPI 后端管理服务（Pod 生命周期管理）  ├── OpenClaw Gateway（AI 会话网关）  ├── 桥接服务（responses-bridge / anthropic-bridge）  └── 数据网关（OpenResty，转发到内部业务系统）  ↓Kubernetes 集群（运行 AI 助手 Pod）  ├── 每个用户 Pod 内含多容器：  │   ├── openclaw-srv（OpenClaw AI 网关）  │   ├── codex-sdk-srv（OpenAI Codex 引擎）  │   ├── claude-code-srv（Anthropic Claude 引擎）  │   ├── dsh-bridge（DeepSeek 引擎桥接）  │   └── sidecar-srv（辅助服务：文件管理、技能执行、模型代理）  └── PVC 持久存储（用户配置和会话数据）
2. 技术栈总览
领域
技术
版本
前端
Vue 3 + TypeScript + Vite
3.5.x / 5.7.x / 6.2.x
前端 UI 库
Element Plus
2.9.x
前端状态管理
Pinia
3.0.x
后端管理服务
Python + FastAPI + Uvicorn
3.12 / 0.116.1 / 0.35.0
Sidecar 服务
Python + FastAPI
3.12 / 0.116.1
桥接服务
Python + FastAPI
3.12 / 0.116.1
AI 运行时（Node.js）
Node.js 22 + ESM
22
OpenClaw 引擎
openclaw npm 包
2026.3.8
Codex 引擎
@openai/codex-sdk
0.142.5
Claude Code 引擎
@anthropic-ai/claude-agent-sdk
0.3.181
DSH 引擎
@deepseek-ai/dsh + 自研桥接
—
API 网关
Nginx 1.19
—
数据网关
OpenResty 1.27.1.2 + Lua
—
容器编排
Kubernetes（GKE）
—
本地开发
Docker Compose
—
CI/CD
GitLab CI
—
IaC
Terraform + Google Cloud provider
4.51.0
数据库
MySQL
—
认证
LDAP + JWT
—
镜像仓库
Harbor（docker.tkamc.domain:80）
—
版本控制
Git + GitLab
—
3. 架构特点
- 多环境双轴线部署：管理平台有测试/生产环境，Pod 集群每个环境分 public（公域）和 private（私域），通过 cluster_id 区分
- 无集中式前端 Store：前端使用 Vue Composition API 在组件内管理状态，后来引入了 Pinia
- 统一 API 响应格式：所有后端接口统一返回 { ok: boolean, data: any }
- 多 AI 引擎集成：一个 Pod 内可切换使用 OpenClaw、Codex、Claude Code、DeepSeek 四种 AI 引擎

二、技术方案
2.1 前端技术方案
Vue 3 + Composition API
Vue 3 的 Composition API（组合式 API）允许开发者把逻辑按功能而非生命周期组织，比传统的 Options API 更灵活。项目使用 <script setup> 语法，这是 Vue 3 推荐的写法，代码更简洁。
TypeScript
TypeScript 是 JavaScript 的超集，为代码添加了静态类型检查（在代码运行前就能发现类型错误）。项目全面使用 TypeScript 编写前端代码，包括组件、路由和 API 请求。
Vite
Vite 是新一代前端构建工具，利用浏览器原生 ES 模块实现极速开发热更新。生产构建使用 Rollup 打包。项目通过 vite.config.ts 配置了开发代理，将 API 请求转发到后端服务。
Element Plus
Element Plus 是一套面向 Vue 3 的企业级 UI 组件库（提供按钮、表格、弹窗等现成组件），是 Element UI 的 Vue 3 版本。项目用它构建管理界面和聊天 UI 的外壳。
Vue Router
Vue Router 是 Vue 官方路由库，用于实现单页应用（SPA，Single Page Application，即页面不刷新整体加载，只局部更新内容）的页面跳转。项目通过路由的 meta.requiresAuth 字段做登录保护。
Pinia
Pinia 是 Vue 3 官方推荐的状态管理库（用于在多个组件之间共享数据，比如当前登录用户信息）。项目后来引入 Pinia 替代了早期直接在组件内用 ref/reactive 管理状态的方式。
ECharts
ECharts 是百度开源的数据可视化图表库，项目用于展示各种统计图表。
xterm
xterm.js 是一个终端模拟器组件，在浏览器中实现命令行终端界面。项目用它为用户提供在 Pod 内执行命令的能力。
WebSocket
前端直接连接 OpenClaw Gateway 的 WebSocket（一种在单个 TCP 连接上进行全双工通信的协议，允许服务器主动推送消息）。消息帧是 JSON 格式，包含 type（消息类型）、id（消息标识）、method（调用的方法）、params（参数）。会话映射关系持久化到 localStorage（浏览器的本地存储）。
2.2 后端管理服务技术方案
FastAPI
FastAPI 是一个现代的 Python Web 框架，基于 ASGI（异步服务器网关接口，允许处理异步请求），支持自动生成 API 文档和参数验证。项目的后端管理服务用它提供所有 REST API 接口。
项目通过 FastAPI 的路由模块化组织接口：
- auth_api — 登录认证
- pods_api — Pod 生命周期管理（创建、停止、删除、列表、状态查询）
- k8s_tunnel_api — K8s 运维隧道
- model_usage_api — 模型用量管理
- pvc_api — PVC 持久卷管理
- image_version_api — 镜像版本管理
- data_gateway_api — 数据网关管理
- menu_permissions_api — 菜单权限
- tkrisk_api — 风控相关接口
Uvicorn
Uvicorn 是一个基于 uvloop 的 ASGI 服务器，用于运行 FastAPI 应用。项目使用 --reload 参数实现代码修改后自动重启。
Pydantic Settings
Pydantic Settings 是 Pydantic 的配置管理库，用于从环境变量加载配置。项目所有后端配置通过 POD_MGR_ 前缀的环境变量覆盖，定义在 Settings 类中。
Kubernetes Python Client
kubernetes==30.1.0 是官方 Kubernetes Python 客户端库，项目用它操作 Kubernetes API，实现 Deployment（部署）、Service（服务）、PVC（持久卷声明）等资源的 CRUD（增删改查）。
PyMySQL
PyMySQL 是一个纯 Python 实现的 MySQL 客户端库。项目用它查询 MySQL 数据库，主要做 LDAP 用户名到 Kubernetes Deployment 名称和 WebSocket URL 的映射。
ldap3
ldap3 是 Python 的 LDAP（轻量目录访问协议，一种用于访问目录服务的协议）客户端库。项目用它在用户登录时做 LDAP bind（绑定验证），即到公司的 LDAP 服务器验证用户名和密码。
PyJWT
PyJWT 是 Python 的 JWT（JSON Web Token，一种用于在网络应用间传递身份认证信息的令牌标准）库。项目用它签发和验证 JWT，实现无状态认证。
PyYAML
PyYAML 用于解析 YAML 文件，项目用它读取 Kubernetes Pod 模板和 ConfigMap 配置文件。
2.3 Sidecar 服务技术方案
Sidecar 是一种部署在 Pod 内部的辅助服务，采用 双端口架构：
- 端口 3010（对外服务）：提供工作区文件管理 API、Skills（技能）管理、Terminal 终端能力
- 端口 4010（仅本地监听 127.0.0.1）：作为模型网关代理，将 /openclaw/v1/*、/codex/v1/*、/anthropic/v1/*、/dsh/v1/* 四类模型请求转发到后端 model-gateway
两个 FastAPI 应用通过 asyncio.gather（Python 异步并发执行多个协程的函数）同时运行，实现内外部通信隔离。
cryptography
cryptography 是 Python 加密库，项目用它做密钥处理和加密操作（如 RSA 密钥管理）。
httpx
httpx 是一个功能完整的 Python HTTP 客户端库，支持同步和异步请求。项目用它转发模型 API 调用。
2.4 桥接服务技术方案
responses-bridge
一个 Python/FastAPI 服务，负责将 OpenAI Responses API 格式的请求（/v1/responses，支持 SSE 流式输出）桥接到后端模型网关。SSE（Server-Sent Events，服务器推送事件）是一种允许服务器持续向客户端推送数据的技术，适合 AI 逐字输出场景。
anthropic-bridge
一个 Python/FastAPI 服务，负责桥接 Anthropic API 格式的请求到后端模型网关。
两个桥接服务都有统一的错误处理机制，将内部错误转换为 OpenAI 标准格式的错误响应。
2.5 AI 运行时镜像技术方案
项目构建了四种 AI 运行时镜像，均基于 Node.js 22：
OpenClaw 镜像
基于 node:22-bookworm（Debian Bookworm 的 Node.js 22 镜像），核心是 openclaw 网关运行时。镜像内置了 Chrome（用于网页渲染）、LibreOffice（用于文档处理）、Python 数据分析库（如 pandas、numpy）和各种文档生成 Node 包。定位为 AI 代理网关，负责会话管理和工具调度。
Codex 镜像（codex-sdk-srv）
基于 node:22-bookworm，核心是 @openai/codex-sdk@0.142.5（OpenAI 的代码生成 SDK）。使用 Express（Node.js 的 Web 框架）封装为 HTTP 服务，使用 Zod（TypeScript 的运行时数据验证库）做请求参数验证。内置了 git、ripgrep（高速代码搜索工具）、fd（文件查找工具）、jq（JSON 处理工具）、curl 等 CLI 工具。
Claude Code 镜像（claude-code-srv）
基于 node:22-bookworm，核心是 @anthropic-ai/claude-agent-sdk@0.3.181（Anthropic 的 Claude Agent SDK）。使用 Express 和 http-proxy-middleware（Express 的 HTTP 代理中间件）封装为 HTTP 服务。依赖 @easyai/responses-facade（项目自研的响应适配包）做响应格式转换。
DSH 镜像（dsh-bridge）
基于 node:22-slim（更精简的 Node.js 镜像），核心是 @deepseek-ai/dsh（DeepSeek 官方 CLI）。通过零依赖（不使用任何外部 npm 包）的 ESM（ECMAScript Module，JavaScript 的官方模块系统）桥接服务封装为 HTTP/WebSocket 接口。桥接服务由三个文件组成：server.mjs（HTTP 服务器）、translator.mjs（请求/响应格式转换）、dsh-client.mjs（DeepSeek CLI 客户端封装）。
responses-facade 共享包
@easyai/responses-facade 是项目自研的 Node.js 包，被 Codex 和 Claude Code 引用，负责统一不同 AI 模型的响应格式，做适配和转换。
2.6 网关与路由技术方案
Nginx 网关
使用 Nginx 1.19 作为统一 API 网关，按 URL 路径路由请求：
- /public/openclaw/*、/public/codex/*、/public/claude-code/*、/public/workspace/* → 公域 OpenClaw Gateway
- /private/openclaw/*、/private/codex/*、/private/claude-code/*、/private/workspace/* → 私域 OpenClaw Gateway
- /ai-assistant-admin/* → FastAPI 后端管理服务
- /* → Vue SPA 静态文件
- /gateway/*、/codex/* → 旧版兼容路由
- 各种业务接口路由 → 转发到内部业务系统
网关配置分两个文件：
- server_DMZ_8085.conf — 公域网关配置，监听 8081 和 8085 端口
- server_Intranet_8086.conf — 私域网关配置，监听 8086 端口
OpenResty 数据网关
OpenResty 1.27.1.2（基于 Nginx + LuaJIT 的高性能 Web 平台，允许在 Nginx 中嵌入 Lua 脚本）作为数据网关。它从管理服务拉取路由配置并缓存，实现动态路由转发。使用 lua-resty-http（Lua 的 HTTP 客户端库）做内部请求转发。数据网关分 public 和 private 两个实例，分别服务公域和私域。
2.7 容器化与编排技术方案
Docker
项目使用多个 Dockerfile 构建不同服务的镜像：
- Dockerfile.admin / Dockerfile.admin.dev — 后端管理服务
- Dockerfile.vue.dev — 前端开发环境
- Dockerfile.openclaw / Dockerfile.openclaw.pub — OpenClaw 运行时
- Dockerfile.codex-sdk-srv — Codex 运行时
- Dockerfile.claude-code-srv — Claude Code 运行时
- Dockerfile.sidecar — Sidecar 服务
- Dockerfile.dsh-bridge — DSH 桥接服务
- Dockerfile.gateway.nginx — Nginx 网关
- Dockerfile.responses-bridge / Dockerfile.anthropic-bridge — 桥接服务
Docker Compose
本地开发使用 docker-compose.yml 编排全栈环境，包含前端热更新、后端服务、网关、代理等。所有服务通过 Docker 网络互联。
Kubernetes
生产部署在 GKE（Google Kubernetes Engine）上，通过 Terraform 管理。每个用户对应一个 Deployment（Kubernetes 的部署资源，管理 Pod 副本），每个 Pod 内含多个容器。使用 PVC（PersistentVolumeClaim，持久卷声明）存储用户配置和会话数据。
Pod 模板按环境区域区分：
- openclaw-pod.yaml — 测试公域
- openclaw-pod.private.yaml — 测试私域
- openclaw-pod.prod.yaml — 生产公域
- openclaw-pod.prod.private.yaml — 生产私域
ConfigMap（Kubernetes 的配置资源，用于注入配置数据）按环境提供不同的配置，包括直接配置和模型网关配置。
ConfigMap Reconciler（配置协调器）
后端管理服务内置了 ConfigMapReconciler，在服务启动时自动将仓库中的 ConfigMap YAML 文件同步到 Kubernetes 集群，确保运行时配置与代码仓库一致。
2.8 CI/CD 技术方案
GitLab CI
使用 GitLab CI 的多级流水线（Child Pipeline）模式，根流水线只负责分发触发入口，实际构建和部署逻辑下沉到各子流水线：
- ci-admin-client-build-deploy.yaml — 后端和前端构建部署
- ci-gateway-data-build-deploy.yaml — 网关和数据网关构建部署
- ci-gateway-nginx-routes-reload.yaml — 网关路由配置热更新
- ci-pod-images-build.yaml — Pod 镜像批量构建
- ci-sidecar-image-build.yaml — Sidecar 镜像构建
- ci-codex-image-build.yaml — Codex 镜像构建
- ci-claude-code-image-build.yaml — Claude Code 镜像构建
- ci-openclaw-image-build.yaml — OpenClaw 镜像构建
- ci-dsh-image-build.yaml — DSH 镜像构建
所有流水线仅在 sitest、uat、release 分支上手动触发。
Harbor 镜像仓库
私有 Docker 镜像存储在 Harbor（企业级 Docker 镜像仓库）中，地址为 docker.tkamc.domain:80。
2.9 基础设施即代码方案
Terraform
使用 Terraform + Google Cloud provider 管理 GKE 集群基础设施。main.tf 定义了：
- GKE 集群（google_container_cluster）
- 抢占式节点池（preemptible=true，使用比标准实例更便宜的临时计算节点，可能被回收）
- GKE 服务（google_container_service），镜像 tag 使用 git commit SHA 自动生成
2.10 认证与鉴权技术方案
LDAP 认证
用户通过 POST /auth/login 登录，后端使用 ldap3 库连接公司 LDAP 服务器做身份验证。验证成功后签发 JWT。
JWT 无状态认证
JWT（JSON Web Token）是一种无状态的认证令牌，服务器不需要在数据库中存储会话信息。项目使用 PyJWT 库签发 JWT，包含用户身份信息、签发者、过期时间等声明。所有需要认证的接口通过 Depends(get_current_user)（FastAPI 的依赖注入机制）自动校验 JWT。
项目还支持加密登录（使用 RSA 密钥对加解密）和 Gateway Token（模型网关专用令牌，有效期 15 分钟）。
RSA 密钥对
keys/ 目录保存 RSA 公钥和私钥，用于加密登录场景。
2.11 数据库技术方案
MySQL
项目使用 MySQL 存储 LDAP 用户名到 Kubernetes Deployment 名称和 WebSocket URL 的映射关系。通过 PyMySQL 库访问。数据库名通过 DB_NAME 环境变量配置。
2.12 K8s 运维隧道技术方案
WebSocket 隧道
Private 区域的 Kubernetes API Server 无法直接访问，项目通过后端 WebSocket 隧道（/ai-assistant-admin/k8s_tunnel/connect）建立到真实 API Server 的 TCP 隧道，配合本地 CLI 工具 scripts/easyai-kubectl，实现端到端 TLS 透传。隧道操作员有白名单限制，仅允许指定人员操作。
2.13 自动化诊断方案
诊断脚本
scripts/diagnose_cowork_session.py 是一个自动化诊断工具，一次性采集 Pod 状态、容器镜像、重启次数、三个容器（openclaw-srv、sidecar-srv、codex-sdk-srv）的错误日志、PVC 配置漂移、模型网关状态等，用于快速定位 Cowork 会话失败问题。
2.14 OpenClaw 插件方案
easyclaw-recorder 插件
项目自研的 OpenClaw 插件 @tk/easyclaw-recorder，使用 TypeScript 编写，通过 OpenClaw 的扩展机制（openclaw.extensions）注册，用于记录 AI 会话。
2.15 Token SDK 方案
tk-token-sdk
项目提供了 Python SDK tk-token-sdk（版本 0.1.1），用于在 Kubernetes Pod 内为 Skill（技能）签发 Token。支持 Python 3.8+，依赖 requests 库。
2.16 测试技术方案
服务
测试框架
前端
Vitest（Vite 原生测试框架）+ @vue/test-utils + jsdom（在 Node.js 中模拟浏览器 DOM 环境）
后端管理服务
pytest
Sidecar
pytest + httpx
桥接服务
pytest
Codex SDK 服务
Vitest + supertest（Node.js HTTP 接口测试库）
Claude Code 服务
Node.js 内置 node --test
DSH Bridge
Node.js 内置 node --test
OpenClaw 插件
Vitest

总结
这是一个技术栈相当丰富的企业级 AI 助手平台项目。核心特点：
1. 混合语言栈：前端 TypeScript + 后端 Python + AI 运行时 Node.js，三种语言协同工作
2. 多 AI 引擎集成：OpenClaw、Codex、Claude Code、DeepSeek 四种引擎可按需切换
3. 双区域部署：每个环境分 public 和 private 两个网络区域，网关端口规则严格区分
4. 微服务架构：管理服务、Sidecar、桥接服务、数据网关各司其职，通过 Docker/Kubernetes 编排
5. 企业级能力：LDAP 认证、JWT 鉴权、GitLab CI/CD、Terraform IaC、Harbor 镜像仓库、自动化诊断工具
