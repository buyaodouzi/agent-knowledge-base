deg-web
一、所用框架/技术栈/架构方式
1. 整体架构
项目采用 微服务架构（Microservices Architecture，即把一个大系统拆分成多个独立运行的小服务，每个服务负责一块业务），前端采用 单页应用（SPA，Single Page Application，即页面不刷新、由 JavaScript 动态渲染内容的网页应用） 模式。所有服务通过 Docker 容器化（即把程序和它依赖的环境打包成一个标准化单元，可以在任何机器上一键运行） 部署，开发环境用 Docker Compose 编排，生产环境用 Kubernetes（K8s，容器集群管理工具）编排。
2. 前端技术栈
技术
版本
说明
Angular
19.2.14
主前端框架（Google 出品的 SPA 框架，用 TypeScript 写代码，编译后生成 HTML/CSS/JS）
Angular Material
19.2.14
UI 组件库（Google 设计风格的可复用界面组件，如按钮、对话框、表格等）
TypeScript
5.8.3
编程语言（JavaScript 的增强版，增加了类型检查，写代码时能发现更多错误）
esbuild
-
构建工具（极快的 JS 打包器，比传统 Webpack 快几十倍，用于生产打包）
ECharts
5.4.3
数据可视化图表库（用来画折线图、柱状图、饼图等）
Highcharts
11.2.0
数据可视化图表库（另一套图表组件，主要用于金融图表）
D3.js
6.6.2
数据可视化引擎（底层图表库，可高度自定义图表样式）
TinyMCE
6.4.2
富文本编辑器（类似 Word 的在线文字编辑器）
ng2-pdfjs-viewer
19.0.0
PDF 预览组件（在网页中查看 PDF 文件）
Katex
0.16.11
数学公式渲染（把 LaTeX 语法的公式渲染成漂亮的数学符号）
Socket.io-client
4.1.1
WebSocket 客户端（实现服务器主动推送数据到浏览器，如实时股价）
RxJS
6.5.5
响应式编程库（用流的方式处理异步操作和事件）
前端采用 多项目（Multi-project）架构，在 angular.json 中定义了三个子项目：
webapp：主应用，即投研平台主站点
web-common：公共库项目，存放跨项目共享的组件和资源
business-common：业务公共库，存放业务级共享组件
3. 后端技术栈
技术
版本
说明
Node.js
18.17 / 20.19.4
JavaScript 服务端运行时（让 JavaScript 能在服务器上运行）
Express
4.17.1
Node.js Web 框架（处理 HTTP 请求的路由和中间件）
TypeScript
5.2.2
后端也用 TypeScript 编写，通过 ts-node 直接执行 .ts 文件
Python / Tornado
3.6
Python Web 框架（异步非阻塞的高性能 Web 框架，用于投研内容服务）
Django
-
Python Web 框架（用于后台管理系统 admin）
4. 配套基础设施
技术
说明
Nginx
反向代理服务器（接收所有外部请求，然后根据 URL 路径转发给不同的后端服务）
Kafka
消息队列（系统间异步通信的中间件，生产者发消息到队列，消费者从队列取消息）
MySQL
8.0.30 关系型数据库（存储用户、报告、日历等业务数据）
Memcached
内存缓存服务（把热点数据放在内存里，加快读取速度）
Redis
内存数据库（类似 Memcached 但功能更强，支持多种数据结构）
MinIO / S3
对象存储服务（存储 PDF 报告、图片等大文件）
Elasticsearch
7.17.0 全文搜索引擎（快速搜索报告、文章等内容）
Neo4j
图数据库（存储实体之间的关联关系，如产业链关系）
FFmpeg
视频处理工具（把视频转成 HLS 格式，即把视频切成小片段实现网页流式播放）
Puppeteer
无头浏览器自动化（用程序控制 Chrome 浏览器，用于截图和生成 PDF）
5. 前端子应用
除了主 Angular 应用外，还有多个独立前端应用：
应用
框架
说明
liteapp
Vue 2 + Element UI
轻量级移动端应用（手机上访问的简化版页面）
broker-app
Vue 2 + Element UI
券商管理应用（独立的券商评分管理系统）
admin (webadmin)
Django 模板
后台管理界面（管理员维护数据的页面）
6. 可观测性与安全
技术
说明
OpenTelemetry (OTEL)
分布式链路追踪（跟踪一个请求在多个服务之间的调用链路，方便排查问题）
Log4js / Python logging
日志记录
SSO 单点登录
一次登录即可访问所有子系统（用户只需要输入一次密码，就能访问平台下所有应用）
JWT (jsonwebtoken)
令牌认证（用户登录后获得一个加密令牌，后续请求携带令牌证明身份）
JSEncrypt
前端 RSA 加密（在浏览器中对敏感数据加密后传输）

二、技术方案
1. 前端构建方案
技术方案：采用 Docker 多阶段构建（Multi-stage Build，即先用一个完整的环境编译代码，再把编译结果复制到一个精简的运行环境，减小最终镜像体积）。
开发环境：Angular CLI 的 ng serve 启动开发服务器，支持热模块替换（HMR，修改代码后浏览器自动刷新），分配 12GB 内存（--max_old_space_size=12192）防止大型项目编译时内存溢出。
生产构建：使用 esbuild 构建器（ng run webapp:esbuild:production），开启代码压缩、Tree-shaking（去掉没用到的代码）、输出文件名哈希化（文件内容变化时文件名会变，解决浏览器缓存问题）。
构建缓存优化：设置 NG_PERSISTENT_BUILD_CACHE=1 持久化构建缓存，通过 npx ngcc 预编译 Angular 兼容性代码，从已有镜像拷贝 node_modules/.cache 加速二次构建。
私有 npm 源：所有构建都配置 http://repo.itops.tkamc.com:8081/repository/npm-mirror/ 作为 npm 包下载源，保证内网环境依赖安装的一致性。
2. 反向代理与路由分发方案
技术方案：Nginx 作为统一入口网关，通过 URL 路径前缀将请求分发到不同后端服务（即反向代理，Reverse Proxy）。
所有外部请求先到达 Nginx（端口 80），Nginx 根据路径前缀（如 /api/v2/ → nodeserver，/api/article/ → Python Tornado 服务）把请求转发给对应的容器。
WebSocket 请求（如实时股价 /api/xinping-price/）特殊配置 proxy_set_header Upgrade 和 Connection "upgrade"，支持协议升级。
流式响应（如 AI 对话 /api/v2/ai_copilot/get_smart_robot_dify_stream）关闭 proxy_buffering，让数据一边生成一边返回给浏览器。
对象存储请求（/qingyun-storage/）根据命名空间（NS）自动路由到测试或生产 S3 存储集群。
安全配置：添加 X-Frame-Options SAMEORIGIN 防止点击劫持（Clickjacking，即恶意网站把你的页面嵌入 iframe 里欺骗用户操作）。
3. 消息驱动方案（Kafka 事件驱动）
技术方案：使用 Kafka 消息队列实现系统间异步通信（即一个服务产生事件后发到 Kafka 队列，另一个服务监听队列并处理，两者不需要直接调用）。
项目中有多个 Kafka 消费者服务，每个监听不同主题（Topic，即消息的分类频道）：
服务
监听主题
功能
kafka-srv
report_analysis
研究报告分析事件
equity-kafka-srv
inner-report-change 等
权益报告变更、因子变化、ESG 新闻
calendar-kafka-srv
invt_res_calendar
投研日历事件
video-hls-kafka-srv
video_hls
视频转码事件
meeting-summary-kafka-srv
meeting_summary
会议纪要事件
fund-realtime-valuation-srv
fund_realtime_valuation
基金实时估值事件
每个消费者通过 GROUP_ID 标识消费组（Consumer Group，即一组消费者共同分摊消息处理，避免重复消费）。
4. 实时数据推送方案
技术方案：使用 WebSocket 协议（一种在单个 TCP 连接上进行全双工通信的协议，服务器可以主动向客户端推送数据）。
xinping-price-srv 服务通过 Socket.io 维护 WebSocket 长连接，将实时股价推送到前端。
msg-center-srv 消息中心服务也通过 WebSocket 推送站内消息通知。
fund-realtime-valuation-srv 基金实时估值服务，通过 Kafka 接收估值数据后经 WebSocket 推送给前端。
Nginx 配置 proxy_http_version 1.1 和 Upgrade 头支持 WebSocket 代理。
5. 文件处理方案
技术方案：针对不同文件类型采用不同的处理工具链。
PDF 处理：使用 Puppeteer（无头 Chrome 浏览器）生成报告 PDF（pptrpdfsrv 服务，把网页渲染后打印成 PDF），前端使用 ng2-pdfjs-viewer 预览 PDF，并自定义 pdf.worker.js 支持数字签名显示。
视频转码：使用 FFmpeg 将视频转为 HLS 格式（HTTP Live Streaming，把视频切成一系列小片段 .ts 文件，配上 .m3u8 播放列表，实现网页流式播放），由 video-hls-kafka-srv 服务处理。
缩略图生成：thumbnail 服务为报告和图片生成缩略图；pptr 服务用 Puppeteer 对页面截图生成预览图。
对象存储：使用 MinIO（兼容 S3 协议的私有对象存储服务）存储和管理文件，通过 @aws-sdk/client-s3 SDK 访问。
6. AI 大模型集成方案
技术方案：后端通过 Node.js 服务作为中间层，代理调用外部 AI 大模型 API。
ai-copilot 服务：集成 OpenAI Azure 接口、智谱 GLM（open.bigmodel.cn）、千询（qianxun.rcrai.com）等多个大模型，提供智能问答、PDF 翻译、主题债分析等功能。
taidb-ai-srv 服务：提供 AI 数据库问答功能。
前端通过 Server-Sent Events（SSE，服务器单向推送事件流）接收 AI 的流式回复，实现打字机效果。
使用 @modelcontextprotocol/sdk（MCP，模型上下文协议）标准化大模型工具调用。
使用 Dify（AI 应用开发平台）编排 AI 工作流，后端通过 get_smart_robot_dify_stream 接口代理 Dify 的流式输出。
7. 身份认证与权限方案
技术方案：SSO 单点登录 + JWT 令牌认证。
ssoserver 服务：处理用户登录认证，登录成功后签发 JWT 令牌（一种包含用户信息的加密字符串，前端每次请求都带上它来证明身份）。
sso 目录下包含多个子系统的登录页面（ai-copilot、deepsearch、km、portal 等），通过 uniform-access 统一访问入口实现跨子系统登录。
Nginx 配置 /sso/ 路径直接读取静态登录页面，/api/sso/ 代理到认证服务。
前端使用 jsencrypt（RSA 非对称加密）对敏感数据加密后传输，防止中间人攻击。
使用 RESTRICT_REFERER 环境变量限制请求来源域名，防止跨站请求伪造（CSRF）。
8. 数据库与缓存方案
技术方案：多数据库分库存储 + 内存缓存。
MySQL：主数据库 web_portal，另有专题库 web_report（报告）、xinping（信评）、equity（权益）、bond_data（债券）、tkcalendar（日历）、omniair_ai_meeting（AI 会议）等。
dbagent：数据库代理服务（Database Agent，作为中间层代理数据库请求，提供连接池和权限控制），通过 dbagent-servers.deve.json 配置数据库连接信息。
etcagent：ETC 配置代理（集中管理各服务的配置项），通过 etc.deve.json 配置。
Memcached：通过 memcproxy 服务提供缓存，部分服务通过 MEMC_CACHE_SWITCH 控制是否启用缓存。
Redis：用于分布式锁、会话管理和数据缓存。
tkproxy：内部服务代理网关（TK Proxy），作为所有后端服务访问底层服务的统一代理入口，通过 tkproxy-services.deve.json 配置服务路由表。
9. 部署与发布方案
技术方案：CI/CD 自动化流水线 + 双轨部署（Docker Compose + Kubernetes）。
CI/CD 流水线（GitLab CI）：定义了 5 个阶段——Version（版本号生成）→ Build（Docker 镜像构建）→ Release（RPM 包发布）→ Notify（通知提交者）→ Deploy（部署）。支持 sitest（测试）、uat（验收）、release（生产）三个分支触发。
Docker Compose 部署：开发环境用 docker-compose.yml 编排所有服务，一键启动/停止全部容器。
K8s 部署：生产环境用 k8s-deploy.yaml 定义各服务的 Deployment 配置，包括副本数、环境变量、端口、数据卷挂载等。K8s 中每个服务默认 2 个副本（replicas: 2）实现高可用（即某个实例挂了另一个还能继续服务）。
RPM 发布：对 Nginx 前端镜像和 Admin 后端镜像，通过 buildrpm 工具打包成 RPM（RedHat Package Manager，Linux 软件包管理格式），通过 Ansible 自动化部署到目标服务器。
多环境配置：通过环境变量 NS（Namespace，命名空间）区分不同环境，同一套代码在不同环境使用不同的配置文件（如 dbagent-servers.sitest.json vs dbagent-servers.deve.json）。
NFS 持久化存储：报告、政策、基金等文件通过 NFS（Network File System，网络文件系统）卷挂载，实现多容器共享文件。
10. 前端可视化方案
技术方案：多图表库混合使用，按场景选择最合适的工具。
ECharts：用于一般性数据图表（折线图、柱状图、饼图、热力图等），覆盖大部分可视化需求。
Highcharts：用于专业金融图表，如 K 线图（蜡烛图）等。
D3.js：用于高度自定义的可视化场景（如知识图谱、产业链关系图），通过 @antv/g6（图可视化引擎）绘制关系网络。
html-to-image：用于将页面元素转为图片（如生成报告封面）。
KaTeX：渲染数学公式（如收益率公式、风险模型公式）。
Prism.js：代码语法高亮（在展示代码片段时给不同关键字上色）。
11. OpenTelemetry 可观测性方案
技术方案：通过 OpenTelemetry SDK 自动收集分布式追踪数据，发送到 OTLP Collector。
各 Node.js 服务配置 OTEL_SERVICE_NAME 标识自身，OTEL_EXPORTER_OTLP_TRACES_PROD_ENDPOINT 和 OTEL_EXPORTER_OTLP_TRACES_TEST_ENDPOINT 分别指向生产和测试环境的 Collector。
自动埋点（Auto-instrumentation）：通过 @opentelemetry/instrumentation-* 插件自动捕获 HTTP 请求、MySQL 查询、Redis 操作、AWS SDK 调用等链路信息，无需手动在代码中插桩。
日志使用 log4js（Node.js）和 Python logging 模块统一管理日志级别和格式。

架构总览图
用户浏览器 │ ▼┌─────────────────────────────────────────────┐│ Nginx 反向代理 (端口 80) ││ 按 URL 路径分发请求到不同后端服务 │└─────────────────────────────────────────────┬──────────────────────┐ │ │ ┌────────────────────┐ ┌──────────┴───────────┐ ┌──────┴──────┐ │ Angular 前端应用 │ │ Node.js 后端服务群 │ │ Python 后端 │ │ (clientapp) │ │ (nodeserver 等) │ │ (Tornado) │ │ Vue 子应用 │ │ Express + TS │ │ │ │ (liteapp/broker) │ │ │ │ 投研内容服务 │ └────────────────────┘ └──────────┬──────────┘ └──────┬──────┘ │ │ ┌──────────────────────────┼─────────────────────┤ │ │ │ ┌─────┴─────┐ ┌───────┴───────┐ ┌────────┴────────┐ │ Kafka │ │ MySQL/Redis │ │ Elasticsearch │ │ 消息队列 │ │ Memcached │ │ Neo4j 图数据库 │ └─────┬─────┘ └───────────────┘ └─────────────────┘ │ ┌──────────┼──────────────────────────┐ │ │ │ ┌─────┴──┐ ┌───┴──────┐ ┌────────┴────────┐ │ FFmpeg │ │ Puppeteer │ │ AI 大模型 API │ │ 视频转码 │ │ PDF/截图 │ │ OpenAI/智谱/千询 │ └────────┘ └──────────┘ └─────────────────┘
以上就是这个项目的完整技术方案描述。总结来说，这是一个 大型金融投研平台，前端以 Angular 19 为主、Vue 2 为辅，后端以 Node.js + Python 双语言栈支撑，通过 Nginx 统一网关、Kafka 消息驱动、多数据库分库存储，以 Docker 容器化部署在 K8s 集群上，集成了 AI 大模型、实时行情推送、PDF 处理、视频转码等丰富功能。
