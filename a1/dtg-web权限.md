dtg-web权限设计方案
一、整体架构
项目采用 三层权限校验体系（即从外到内逐层把关，每一层只关注自己负责的验证维度）：
请求流入 │ ▼┌─────────────────────────────────────────────┐│ 第一层：身份认证（Authentication，确认"你是谁"） ││ - 前端：AuthGuard（路由守卫，检查是否登录） ││ - 后端：auth 中间件（验证 JWT 令牌） │└────────────────────┬────────────────────────┘ │ 通过 ▼┌─────────────────────────────────────────────┐│ 第二层：功能权限（Authorization，确认"你能做什么"） ││ - 前端：PermissionGuard（路由级权限守卫） ││ - 前端：PermissionDirective（元素级权限指令） ││ - 前端：CheckPermission（核心位运算校验函数） ││ - 后端：permission 中间件（接口级权限校验） │└────────────────────┬────────────────────────┘ │ 通过 ▼┌─────────────────────────────────────────────┐│ 第三层：数据权限（Data Authorization，确认"你能看到哪些数据"）││ - 后端：getSqlCondition（行/列级数据过滤） ││ - 后端：PermissionManageHelper（数据权限查询） │└─────────────────────────────────────────────┘

二、第一层：身份认证（Authentication）
身份认证解决的核心问题是"确认当前请求来自一个合法的已登录用户"。
2.1 前端登录流程
技术方案：SSO 单点登录 + JWT 令牌持久化。
登录入口：用户在 /login 页面输入用户名和密码，前端调用 /api/auth/login 接口。
令牌签发：后端验证成功后，返回 access_token（访问令牌）和 refresh_token（刷新令牌）。
令牌存储：前端通过 PersistenceService 将令牌持久化到本地存储（localStorage），设置 is_login = true。
多环境兼容：支持 tide_token（外部业务系统的令牌），通过 JWT payload 中的 iss（issuer，签发者标识）字段校验当前域名与令牌所属环境是否匹配。生产域名列表与测试域名列表分别对应不同的 iss 值。
2.2 前端路由守卫（AuthGuard）
技术方案：Angular Router 的 CanActivate 守卫（路由导航前执行的拦截器，返回 false 则阻止导航）。
AuthGuard 在每次路由跳转前检查：
如果用户已登录（isLogin() 返回 true），允许通过
如果用户未登录，重定向到 /login?target=原始URL（登录后跳回原页面）
特殊域名处理：如果当前域名属于"百晓生"（AI 助手），强制跳转到 /chat 页面，不允许访问其他页面
404 域名处理：特定域名下未登录则跳转 404 页面
Widget（外部嵌入卡片）路径免登录，方便第三方嵌入
2.3 后端 JWT 验证中间件
技术方案：Express 中间件 + 远程 JWT 验证。
后端 auth 中间件处理每个需要认证的 API 请求：
从请求头 Authorization: Bearer <token> 提取 JWT 令牌
调用 jwtserv（JWT 服务）的 verify 接口验证令牌有效性
验证通过后，从令牌中解析出用户信息（ldap 即工号、uid 即用户 ID），存入请求上下文 req.ctx.session
验证失败返回 HTTP 403
2.4 后端认证装饰器
技术方案：TypeScript 装饰器（Decorator，一种特殊的函数，可以附加到类上自动添加属性或行为）。
@auth // 标记这个 Controller 需要登录认证class MyController { ... }
@auth 装饰器会在 Controller 类上添加 needAuth = true 属性，框架基础路由器检查此属性来决定是否挂载 auth 中间件。
三、第二层：功能权限（Functional Authorization）
功能权限解决的核心问题是"这个用户是否有权访问某个功能模块或页面"。
3.1 权限模型：位运算（Bitmask）
技术方案：使用 BigInt 位掩码（Bitmask，即用二进制数的每一位表示一个权限，1 表示有该权限，0 表示无）。
每个功能权限对应一个唯一的位偏移量，如 宏观查看 = 1 << 0（第 0 位），MVPCT估值面 = Math.pow(2, 122)（第 122 位）
前端定义了 420+ 个权限枚举值（从第 0 位到第 419 位）
用户的权限以一个 超长二进制字符串 存储（每一位对应一个权限），如 "110100...000"（第 0 位是最低位）
权限之间支持 或运算（|），如 BigInt(Permission.权益产业领袖大会查看) + BigInt(Permission.权益产业领袖大会管理) 表示满足任一即可
通俗解释：想象一排 420 个开关，每个开关对应一个功能权限。用户登录后获得一串开关状态（开=有权限，关=无权限）。检查权限时只需看对应的开关是否打开。
3.2 前端权限校验核心函数（CheckPermission）
技术方案：二进制位比对算法。
CheckPermission(用户权限二进制串, 需要的权限数组): 对需要的权限数组中每个权限: 将权限值转为二进制串 逐位检查：如果该权限的某一位为 1，且用户的对应位也为 1 → 该权限通过 如果该权限不通过 → 整体不通过 所有权限都通过 → true
逻辑规则：
权限数组内的多个权限是 AND 关系（全部满足才通过）
单个权限值如果是多个权限的或运算结果（如 权限A + 权限B），则是 OR 关系（满足任一即可）
3.3 前端路由级权限守卫（PermissionGuard）
技术方案：Angular 路由 data 配置 + CanActivate 守卫。
路由配置示例：
{ path: 'mvpct-framework/value', component: MvpctValueComponent, data: { permissions: [Permission.MVPCT框架, Permission.MVPCT估值面] } }
PermissionGuard 在路由导航前：
从路由配置 route.data.permissions 获取该页面需要的权限列表
调用 UserinfoService.getUserInfo() 获取当前用户信息（含权限二进制串）
调用 CheckPermission() 校验
有权限 → 放行；无权限 → 重定向到 /data-platform/no-auth（无权限页面），并更新标签页标题为"暂无权限"
3.4 前端元素级权限指令（appPermission Directive）
技术方案：Angular 结构型指令（Directive，可以给 HTML 元素添加行为的标记）。
用法：<button [permission]="[Permission.某权限]">按钮</button>
PermissionDirective 在组件初始化时：
从 UserinfoService 获取用户权限
调用 CheckPermission() 校验
有权限 → 添加 enabled class，移除 disabled 和 hidden class
无权限 → 添加 disabled 和 hidden class，移除 enabled class（按钮变灰且隐藏）
3.5 前端菜单权限过滤
技术方案：菜单配置中每个菜单项携带 permissions 字段和 show 字段。
菜单加载时遍历菜单树，对每个菜单项：
如果 show: false（隐藏），需要判断用户是否有 permissions 中的权限，有则显示，无则隐藏
如果 gray: true（置灰），菜单显示但不可点击（功能开发中）
activeLinks 用于模糊匹配当前 URL 高亮菜单（当 URL 带参数时也能正确选中）
3.6 后端接口级权限中间件
技术方案：Express 中间件 + 位运算校验。
后端 checkPermission 中间件：
从请求上下文获取用户的 ldap（工号）
调用 auth 服务的 /app/authentication 接口，获取用户的所有角色权限列表
将每个权限枚举值转为二进制，通过 按位或运算（bitOrOperate） 合并为一个二进制权限串
调用 checkUserPermission() 进行位比对校验
校验通过 → 将用户权限存入上下文，调用 next() 继续
校验失败 → 返回 { ok: false, err_type: 3, err_code: PERMISSION_ERROR }
3.7 后端权限装饰器
@permission([Permission.某权限]) // 标记这个 Controller 需要哪些权限class MyController { ... }
@permission 装饰器在 Controller 类原型上添加 permission 属性，框架基础路由器检查此属性并自动挂载 checkPermission 中间件。
四、第三层：数据权限（Data Authorization）
数据权限解决的核心问题是"用户有权访问某功能，但能看到哪些数据行和字段"。
4.1 数据权限模型
技术方案：基于资源（Source）的行列级数据权限控制。
数据权限包含以下维度：
sourceType：资源类型（如 MySQL 表、ES 索引等）
sourceName：资源名称（具体的表名或索引名）
allBanned：是否全表禁用（如果为 true，用户看不到该资源的任何数据）
columns：被禁用的字段列表（即用户看不到这些列）
authRule：行限制规则（二维数组，支持 AND/OR 组合条件）
4.2 行级数据过滤（SQL 条件生成）
技术方案：将权限规则自动转换为 SQL WHERE 子句。
transToSql() 函数将 authRule 规则转换为 SQL 条件：
规则: [{ param: "dept", operation: 0(=), valueA: "投研部" }]→ SQL: (dept = '投研部')
规则: [{ param: "amount", operation: 5(>=且= '100' AND amount < '1000')
多规则 AND: nextOperation = 1多规则 OR: nextOperation = 2
通俗解释：比如用户只能看到本部门的数据，系统自动在 SQL 查询里加上 WHERE dept = '投研部' 条件，用户自己不需要手动加过滤条件。
4.3 数据权限查询流程
用户请求查询接口
后端通过 getSqlCondition() 调用 auth 服务的 /data/authentication 接口
传入用户 ldap 和数据资源信息（sourceType + sourceName）
返回该用户对该资源的权限规则（禁用字段列表 + 行过滤规则）
将规则转为 SQL 条件，拼接到业务查询 SQL 中
如果 allBanned = true，直接返回空数据

五、用户信息获取机制
5.1 前端用户信息加载
技术方案：懒加载 + 请求队列合并。
UserinfoService 采用以下策略优化用户信息获取：
首次调用 getUserInfo() 时，发起 /api/auth/userinfo 请求
请求进行中时，后续调用加入 等待队列（避免并发重复请求）
请求完成后，缓存用户信息到内存，后续调用直接返回缓存（无需再次请求）
clearUserInfo() 清除缓存（如退出登录时）
返回的 UserinfoBean 包含：uid、loginname、dispname（显示名）、ldap（工号）、permission（权限二进制串）。
5.2 后端用户权限查询
技术方案：通过 PermissionManageHelper 调用 auth 微服务。
支持以下查询：
getUserPermissionById({ ldap })：根据工号获取用户应用权限
getUserDataPermission({ ldap, source })：获取用户的数据权限（行列过滤规则）
getUserByPermission({ sourceNames, keywords })：根据权限反查拥有该权限的用户列表
getRoleByRoleInfo({ roleName, roleType })：查询角色信息

六、安全防护措施
措施
实现方式
说明
RESTRICT_REFERER
环境变量配置白名单域名
后端服务校验请求 Referer 头，只允许白名单内域名的请求通过，防止跨站请求伪造（CSRF，攻击者冒充用户发起请求）
JWT 签发者校验
前端 checkEnvIssMatch()
校验 JWT 中的 iss 字段与当前域名环境匹配，防止测试环境令牌在生产环境使用
X-Frame-Options
Nginx 配置 SAMEORIGIN
只允许同源页面在 iframe 中嵌入本站，防止点击劫持（Clickjacking，攻击者用透明 iframe 诱导用户操作）
Content-Security-Policy
Nginx 配置 frame-ancestors
精确控制哪些域名可以在 iframe 中嵌入本站
Bearer Token
请求头 Authorization: Bearer <token>
每次 API 请求都携带 JWT 令牌，不依赖 Cookie，减少 CSRF 风险
登录失败处理
后端返回 HTTP 403
认证失败直接拒绝请求，不泄露系统内部信息

七、权限校验全流程图
用户访问页面 │ ▼┌─ AuthGuard ──────────────────────────────┐│ 检查 localStorage 中是否有 access_token ││ ├─ 有 → 通过，继续 ││ └─ 无 → 跳转 /login?target=原URL │└──────────────────┬───────────────────────┘ │ ▼┌─ PermissionGuard ─────────────────────────┐│ 从路由 data.permissions 获取所需权限 ││ 调用 UserinfoService.getUserInfo() ││ 调用 CheckPermission(用户权限, 所需权限) ││ ├─ 通过 → 允许导航到该页面 ││ └─ 不通过 → 跳转 /data-platform/no-auth │└──────────────────┬───────────────────────┘ │ ▼页面渲染，元素级权限检查┌─ PermissionDirective ─────────────────────┐│ ││ 调用 CheckPermission() → 控制元素显示/隐藏 │└──────────────────┬───────────────────────┘ │ ▼ 用户操作触发 API 请求┌─ 后端 auth 中间件 ────────────────────────┐│ 从 Authorization 头提取 JWT ││ 调用 jwtserv/verify 验证令牌 ││ ├─ 有效 → 解析 ldap/uid 存入上下文 → 继续 ││ └─ 无效 → 返回 403 │└──────────────────┬───────────────────────┘ │ ▼┌─ 后端 checkPermission 中间件 ──────────────┐│ 根据 ldap 查询用户角色权限 ││ 合并为二进制权限串 ││ 调用 checkUserPermission() 位运算校验 ││ ├─ 通过 → 存入上下文 → 继续 ││ └─ 不通过 → 返回 PERMISSION_ERROR │└──────────────────┬───────────────────────┘ │ ▼┌─ 数据权限过滤 ────────────────────────────┐│ 调用 auth 服务获取用户数据权限 ││ 将行过滤规则转为 SQL WHERE 条件 ││ 将列禁用规则排除查询字段 ││ 执行带权限过滤的 SQL 查询 │└──────────────────────────────────────────┘
总结：项目采用 三层递进式权限校验，基于 BigInt 位掩码 实现高性能的功能权限判断，支持 420+ 个细粒度权限点，后端通过 SQL 条件自动注入 实现行列级数据权限控制，整体方案兼顾了安全性、性能和可维护性。
