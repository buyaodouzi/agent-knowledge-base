midel-gateway
一、所用框架/技术栈
类别
技术
说明
开发语言
TypeScript
从 package.json 的 "type": "module" 可以看出，项目使用 ES Module 规范，TypeScript 全量覆盖后端和前端代码
后端框架
Fastify (fastify v4)
一个高性能的 Node.js Web 框架（类似于常见的 Express 或 Spring Boot），负责处理所有 HTTP 请求
前端框架
Vue + Vite
位于 portal-vue/ 目录，用 Vue 3 构建 Web 管理控制台，Vite 负责前端打包和开发服务器
数据库
MySQL 8.0
关系型数据库（类似于用表格存储数据的系统），存储用户、配额、请求流水等数据
ORM 框架
Prisma (@prisma/client v5)
对象关系映射工具——你可以理解为"帮你用代码写查询，不用手写 SQL"的中间层
鉴权库
@fastify/jwt、@fastify/cookie
分别处理 JWT 令牌验证（一种安全的身份验证机制）和浏览器 Cookie 管理
目录集成
ldapts
LDAP 协议客户端（LDAP 是企业内部常用的用户目录服务，用于查询员工信息和组织架构）
HTTP 客户端
undici
Node.js 官方推荐的高性能 HTTP 请求库，用于向下游模型服务转发请求
Token 计算
@huggingface/tokenizers
用于在本地估算文本的 Token 数量（Token 是大语言模型计费的基本单位）
链路追踪
OpenTelemetry (@opentelemetry/api、@opentelemetry/sdk-node)
分布式追踪标准——可以理解为"给每个请求贴上追踪标签，方便排查问题"
测试框架
Vitest
Node.js 生态的测试框架（类似于 Java 的 JUnit、Python 的 pytest）
运行时工具
tsx
可以直接运行 TypeScript 代码的工具，开发时不需要先编译再运行
容器化
Docker（基于 node:20-bookworm-slim）
把应用和它的依赖打包成标准镜像，实现"一次构建，到处运行"
编排部署
Kubernetes（3 套部署配置）
容器编排系统——可以理解为"自动管理大量容器、自动扩缩容、自动重启"
CI/CD
GitLab CI
持续集成/持续部署——代码推送后自动构建、测试、部署

二、技术方案
1. 接口兼容方案（OpenAI 兼容接口）
网关对外暴露 OpenAI API 兼容接口，即接口的请求/响应格式与 OpenAI 官方 API 完全一致。这样做的好处是：用户无需修改代码，只需要把 api.openai.com 换成网关地址即可。
从 src/app.ts 可以看到，网关支持三种兼容接口：
- /v1/chat/completions — OpenAI Chat Completions 格式（最常用的对话接口）
- /v1/responses — OpenAI Responses API 格式
- /v1/messages — Anthropic Messages 格式（Claude 的接口格式）
网关还支持 SSE（Server-Sent Events）流式响应——即像打字机一样逐字返回结果。当下游模型以流式返回时，网关通过 src/http/sse-relay.ts 实时转发给客户端。
2. JWT 和 Bearer Token 鉴权方案
网关支持双重鉴权机制，从 src/middleware/auth.ts 可以看到：
a) API Key 鉴权（Bearer Token）
- 用户在门户控制台创建个人 API Key 或系统 API Key
- 调用时通过 Authorization: Bearer <key>、api-key 或 x-api-key 头传入
- API Key 的明文不会存数据库，只存哈希值（哈希 = 单向加密，不可逆推）
- 前缀区分类型：mgk_（个人 Key）和 mgs_（系统 Key）
b) Sidecar JWT 鉴权
- 当 Sidecar（侧车，即与模型网关配合运行的辅助程序）代理用户请求时，会生成一个 JWT 令牌
- JWT（JSON Web Token）是一种将用户信息编码到令牌中的标准格式
- 网关通过非对称密钥验证令牌的真实性（密钥存在 keys/ 目录）
- 令牌中包含：LDAP 账号、Pod 名称、命名空间、来源标识等
c) 监听器分离
网关还做了监听器层面的隔离——public 监听器只接受个人 API Key，service 监听器只接受系统 API Key 或 Sidecar JWT，防止凭证混用。
3. LDAP 集成（用于 AB 路由）
通过 ldapts 库连接企业 LDAP 目录服务。LDAP（轻量级目录访问协议）是组织内部管理员工信息的标准协议。
网关利用 LDAP 获取的用户属性实现 AB 路由：
- AB 路由 = A/B 测试路由，即根据用户属性（如部门、职级）将流量分配到不同模型或不同提供商
- 例如：技术部门走模型 A，业务部门走模型 B
- 配置通过 config/model-route-profile-registry.*.json 管理
4. 数据库交互方案
应用代码 (TypeScript)  - Prisma Client（类型安全的查询 API）- MySQL 数据库（实际存储数据）

Prisma 方案详解：
- Schema 定义：在 prisma/schema.prisma 中用声明式语法定义所有数据表结构，包括字段类型、索引、唯一约束、关联关系
- 自动生成 Client：通过 prisma generate 命令自动生成类型安全的 TypeScript 查询代码（输出到 generated/prisma/），开发者调用时享有完整类型提示
- 迁移管理：通过 prisma migrate 管理数据库表结构变更，每次变更生成一个迁移文件（prisma/migrations/ 下已有 20+ 个迁移），支持版本化回滚
- 多数据库连接：项目通过环境变量 MODEL_GATEWAY_DATABASE_URL 和 WEB_PORTAL_DATABASE_URL 分别连接网关自身数据库和外部 Web Portal 数据库（src/db/client.ts 和 src/db/web-portal-client.ts）
核心数据表包括：
- GatewayUser — 用户主表
- GatewayQuotaLimit / GatewayQuotaCounter — 配额限制与计数
- GatewayApiKey — API Key 管理
- GatewayRequestLedger — 请求流水审计表（最核心的审计表）
- GatewayModelPolicy — 模型策略目录
5. Node.js 方案
Node.js 是整个项目的运行时基础，承担以下角色：
a) 网关服务
- 基于 Fastify 框架，监听端口 3011
- 接收客户端请求 → 鉴权 → 查配额 → 路由到下游模型 → 流式返回结果
- 支持优雅关闭——收到关闭信号时不再接受新请求，等已有请求处理完毕
b) 路由服务
- 独立的路由监听器（端口 3012），用于 Sidecar 等服务间调用
c) 定时任务/脚本
- 目录同步：从 Web Portal 同步用户和部门信息
- 配额管理：配额重建、上游用量检查
- 冒烟测试：生产环境健康检查
d) 前端开发服务
- Vite 开发服务器（端口 5173），用于 Vue 前端的热更新开发
e) SSE 流式转发
- 处理 Server-Sent Events 流式响应，逐帧解析并转发给客户端
6. 部署方式
项目采用 Docker 多阶段构建 + Kubernetes 编排 + GitLab CI 自动化 的完整部署方案：
a) Docker 多阶段构建（Dockerfile）
构建过程分为四个阶段：
1. base — 安装系统依赖（openssl）和配置内网镜像源
2. deps — 安装 npm 依赖（npm ci）
3. build — 生成 Prisma Client + TypeScript 编译（tsc 输出到 dist/）
4. runtime — 最终运行镜像，只包含生产必需文件（编译产物 + 依赖 + 配置 + 密钥）
b) Nginx 前端容器（Dockerfile.nginx）
Vue 前端单独构建为静态文件，部署到 Nginx 容器中，Nginx 负责静态资源服务并反向代理 API 请求到网关后端。
c) Kubernetes 编排
三套独立的 K8s 配置：
- k8s-deploy.yaml — 主网关服务（public 监听器，面向最终用户）
- k8s-deploy-api.yaml — API 服务（service 监听器，面向系统集成）
- k8s-deploy-ops.yaml — 运维服务（管理接口、可观测性）
d) 开发环境（docker-compose.yml）
本地开发使用 Docker Compose 编排，包含：
- mysql — MySQL 数据库
- model-gateway — 后端服务（热更新）
- portal-vue — 前端开发服务器（热更新）
- gateway-nginx — Nginx 反向代理（统一入口）
- httpproxy — 内网 HTTP 代理
e) CI/CD 流水线
GitLab CI 配置在 .gitlab/ci/ 下，分 test 和 prod 两套流水线：
- test.pipeline.yml / test.ops.pipeline.yml — 测试环境
- prod.pipeline.yml / prod.ops.pipeline.yml — 生产环境
代码推送后自动执行：安装依赖 → 生成 Prisma Client → TypeScript 编译 → 运行测试 → 构建 Docker 镜像 → 部署到 K8s
f) 多环境管理
通过环境变量 NS 区分环境（如 dtg-test、dtg-prod），对应不同的：
- 配置文件（config/*.test.json vs config/*.prod.json）
- 数据库连接（MODEL_GATEWAY_DATABASE_URL）
- 鉴权密钥（keys/dtg-test.pem vs keys/dtg-prod.pem）
