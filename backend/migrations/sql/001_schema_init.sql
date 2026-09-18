-- =====================================================================
-- 001_schema_init.sql —— AI Agent 知识库项目 初始建表脚本（22 张表）
-- ---------------------------------------------------------------------
-- 用法：
--   mysql -u kb_user -p agent_kb < backend/migrations/sql/001_schema_init.sql
--   或执行 python scripts/init_db.py
--
-- 约定：
--   1. 引擎统一 InnoDB，字符集统一 utf8mb4 / utf8mb4_unicode_ci（中文与 emoji 都能存）。
--   2. 时间列统一 DATETIME（不用 TIMESTAMP，避开 2038 上限）。
--   3. 每个字段末尾的 COMMENT 就是该字段的用途说明，与 ORM 模型里的 comment 一致。
--   4. 表按外键依赖顺序排列，可直接整体执行；重跑安全（IF NOT EXISTS）。
--   5. 本文件只建结构，不含初始数据；角色/权限点的初始化数据另见后续 seed 脚本。
--
-- 重建方法（会清空数据，仅开发环境使用）：按本文件末尾注释里的 DROP 顺序执行。
-- =====================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 1;


-- ---------------------------------------------------------------------
-- 一、登录与资料域（4 张）
-- ---------------------------------------------------------------------

-- 1. 登录信息表：只放登录标识，不含任何密码数据
CREATE TABLE IF NOT EXISTS `user_login` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '用户 ID，全局身份锚点，其他所有表统一引用此列',
  `username`   VARCHAR(64)     NOT NULL                COMMENT '登录名，唯一；账号注销时改写为 原名#deleted#ID 以释放名字占用',
  `user_type`  TINYINT         NOT NULL DEFAULT 1      COMMENT '账号类型：1普通用户 2系统账号（程序调用，不供人登录）',
  `created_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '账号创建时间',
  `updated_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_login_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='登录信息表（登录标识）';

-- 2. 用户凭据表：密码哈希与哈希策略，与 user_login 一对一
CREATE TABLE IF NOT EXISTS `user_credential` (
  `user_id`              BIGINT UNSIGNED NOT NULL COMMENT '用户 ID，与 user_login.id 一一对应',
  `password_hash`        VARCHAR(255)    NULL     COMMENT '密码哈希值，绝不存明文；系统账号可为空。长度留 255 以便换 argon2',
  `password_algo`        VARCHAR(20)     NULL     COMMENT '当前哈希算法(bcrypt/argon2id/pbkdf2)，登录时据此校验并决定是否触发渐进升级',
  `salt`                 VARCHAR(64)     NULL     COMMENT '盐，仅 PBKDF2 等方案使用；bcrypt/argon2 盐内嵌，此列为空',
  `password_updated_at`  DATETIME        NULL     COMMENT '上次改密时间，支撑密码过期策略与安全审计',
  `must_change_password` TINYINT         NOT NULL DEFAULT 0 COMMENT '强制改密标记：管理员重置或下发初始密码后为 1，用户改密后清零',
  `last_change_type`     TINYINT         NULL     COMMENT '最近一次凭据变更方式：1首次设置 2用户自助修改 3管理员重置 4算法渐进升级',
  `created_at`           DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '凭据创建时间',
  `updated_at`           DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间；等价于凭据最后变更时间',
  PRIMARY KEY (`user_id`),
  CONSTRAINT `fk_credential_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户凭据表（密码哈希与策略）';

-- 3. 用户平台信息表：平台对账号的管理状态与活跃统计
CREATE TABLE IF NOT EXISTS `user_platform` (
  `user_id`          BIGINT UNSIGNED NOT NULL COMMENT '用户 ID，与 user_login.id 一一对应',
  `status`           TINYINT         NOT NULL DEFAULT 1 COMMENT '账号状态：1启用 0禁用 2锁定 3已注销，登录时校验',
  `login_fail_count` INT             NOT NULL DEFAULT 0 COMMENT '连续登录失败次数，达阈值触发锁定',
  `locked_until`     DATETIME        NULL     COMMENT '锁定截止时间，超时自动解锁',
  `last_login_at`    DATETIME        NULL     COMMENT '上次登录时间',
  `last_login_ip`    VARCHAR(45)     NULL     COMMENT '上次登录 IP，45 字符兼容 IPv6，用于异常登录排查',
  `last_active_at`   DATETIME        NULL     COMMENT '最后活跃时间（含提问、上传等操作），用于活跃度统计',
  `login_count`      INT             NOT NULL DEFAULT 0 COMMENT '累计登录次数，廉价统计列',
  `remark`           VARCHAR(255)    NULL     COMMENT '平台备注：谁开的账号、封禁原因等',
  `created_at`       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `updated_at`       DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  `deleted_at`       DATETIME        NULL     COMMENT '软删除时间（注销时间），NULL 表示账号有效',
  PRIMARY KEY (`user_id`),
  KEY `idx_platform_status` (`status`),
  KEY `idx_platform_last_login` (`last_login_at`),
  CONSTRAINT `fk_platform_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户平台信息表（状态与统计）';

-- 4. 用户信息表：身份信息、联系方式与个人资料
CREATE TABLE IF NOT EXISTS `user_info` (
  `user_id`                 BIGINT UNSIGNED NOT NULL COMMENT '用户 ID，与 user_login.id 一一对应',
  `nickname`                VARCHAR(64)     NULL     COMMENT '界面显示名，可与登录名不同',
  `avatar_url`              VARCHAR(512)    NULL     COMMENT '头像地址',
  `email`                   VARCHAR(128)    NULL     COMMENT '邮箱：可作为备选登录方式、找回密码与通知，唯一',
  `email_verified`          TINYINT         NOT NULL DEFAULT 0 COMMENT '邮箱是否已验证：0否 1是',
  `phone`                   VARCHAR(20)     NULL     COMMENT '手机号：备选登录方式与短信验证',
  `phone_verified`          TINYINT         NOT NULL DEFAULT 0 COMMENT '手机号是否已验证：0否 1是',
  `real_name`               VARCHAR(64)     NULL     COMMENT '真实姓名，来自身份证',
  `gender`                  TINYINT         NULL     COMMENT '性别：0未知 1男 2女，由身份证第 17 位推导（奇男偶女）',
  `birth_date`              DATE            NULL     COMMENT '出生日期，取身份证第 7-14 位；年龄由此实时计算，不落 age 字段',
  `id_card_no`              VARCHAR(128)    NULL     COMMENT '身份证号 AES 密文，绝不存明文',
  `id_card_hash`            CHAR(64)        NULL     COMMENT '身份证号 SHA-256，用于唯一性校验（密文无法建唯一索引）',
  `region_code`             CHAR(6)         NULL     COMMENT '户籍行政区划码，取身份证前 6 位',
  `registered_address`      VARCHAR(255)    NULL     COMMENT '户籍地址；由前 6 位行政区划码解析，或由实名认证接口直接回填',
  `id_card_issue_authority` VARCHAR(64)     NULL     COMMENT '身份证签发机关（国徽面信息）',
  `id_card_valid_from`      DATE            NULL     COMMENT '证件有效期起',
  `id_card_valid_to`        DATE            NULL     COMMENT '证件有效期止；长期有效为 NULL',
  `id_card_front_url`       VARCHAR(512)    NULL     COMMENT '证件人像面照片地址',
  `id_card_back_url`        VARCHAR(512)    NULL     COMMENT '证件国徽面照片地址',
  `real_name_status`        TINYINT         NOT NULL DEFAULT 0 COMMENT '实名状态：0未认证 1待审核 2已认证 3驳回',
  `real_name_verified_at`   DATETIME        NULL     COMMENT '实名认证通过时间',
  `company`                 VARCHAR(128)    NULL     COMMENT '所在公司 / 组织',
  `job_title`               VARCHAR(64)     NULL     COMMENT '职位',
  `industry`                VARCHAR(64)     NULL     COMMENT '所属行业，用于推荐默认知识库',
  `city`                    VARCHAR(64)     NULL     COMMENT '常驻城市',
  `bio`                     VARCHAR(512)    NULL     COMMENT '个人简介',
  `tags`                    JSON            NULL     COMMENT '兴趣 / 擅长标签数组，用于个性化检索',
  `preference`              JSON            NULL     COMMENT '偏好设置：回答语言、回答风格、默认知识库 ID 等',
  `created_at`              DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`              DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `uk_info_email` (`email`),
  UNIQUE KEY `uk_info_id_card_hash` (`id_card_hash`),
  CONSTRAINT `fk_info_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户信息表（身份、联系方式、资料）';


-- ---------------------------------------------------------------------
-- 二、认证周边域（3 张）
-- ---------------------------------------------------------------------

-- 5. 登录令牌表：刷新/访问令牌的持久化记录，支撑登出即失效与设备管理
CREATE TABLE IF NOT EXISTS `user_token` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `user_id`     BIGINT UNSIGNED NOT NULL COMMENT '令牌所属用户 ID',
  `token_hash`  CHAR(64)        NOT NULL COMMENT '令牌的 SHA-256，只存哈希不存原文',
  `token_type`  TINYINT         NOT NULL DEFAULT 2 COMMENT '令牌类型：1访问令牌 2刷新令牌',
  `device_info` VARCHAR(255)    NULL     COMMENT '设备标识，支撑登录设备列表',
  `client_ip`   VARCHAR(45)     NULL     COMMENT '签发令牌时的客户端 IP',
  `user_agent`  VARCHAR(255)    NULL     COMMENT '浏览器 / 客户端 User-Agent',
  `issued_at`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '签发时间',
  `expires_at`  DATETIME        NOT NULL COMMENT '过期时间，过期即失效',
  `revoked_at`  DATETIME        NULL     COMMENT '失效时间：登出或踢下线时写入',
  `is_revoked`  TINYINT         NOT NULL DEFAULT 0 COMMENT '是否已失效：0有效 1已失效',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_token_hash` (`token_hash`),
  KEY `idx_token_user` (`user_id`, `is_revoked`),
  CONSTRAINT `fk_token_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='登录令牌表';

-- 6. 登录日志表：每次登录尝试都留痕，用于安全审计与撞库检测
CREATE TABLE IF NOT EXISTS `user_login_log` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `user_id`     BIGINT UNSIGNED NULL     COMMENT '登录用户 ID；账号不存在或未注册时的失败登录为空',
  `username`    VARCHAR(64)     NULL     COMMENT '本次输入的登录名（冗余），用于审计撞库行为',
  `login_type`  TINYINT         NOT NULL DEFAULT 1 COMMENT '登录方式：1密码 2邮箱验证码 3手机验证码',
  `success`     TINYINT         NOT NULL DEFAULT 0 COMMENT '是否成功：0失败 1成功',
  `fail_reason` VARCHAR(64)     NULL     COMMENT '失败原因：密码错误 / 账号锁定 / 账号禁用 / 验证码过期',
  `client_ip`   VARCHAR(45)     NULL     COMMENT '客户端 IP，兼容 IPv6',
  `user_agent`  VARCHAR(255)    NULL     COMMENT '浏览器 / 客户端 User-Agent',
  `device_info` VARCHAR(255)    NULL     COMMENT '设备标识，用于异地登录提醒',
  `created_at`  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '登录尝试时间',
  PRIMARY KEY (`id`),
  KEY `idx_login_user_time` (`user_id`, `created_at`),
  KEY `idx_login_ip_time` (`client_ip`, `created_at`),
  CONSTRAINT `fk_loginlog_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='登录日志表';

-- 7. 验证码表：邮箱 / 短信验证码的签发与校验
CREATE TABLE IF NOT EXISTS `verify_code` (
  `id`                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `target`            VARCHAR(128)    NOT NULL COMMENT '接收方：邮箱地址或手机号',
  `target_type`       TINYINT         NOT NULL DEFAULT 1 COMMENT '接收方类型：1邮箱 2手机',
  `scene`             TINYINT         NOT NULL COMMENT '使用场景：1注册 2登录 3找回密码 4换绑邮箱 5换绑手机',
  `code_hash`         CHAR(64)        NOT NULL COMMENT '验证码的 SHA-256（含随机盐），不存明文',
  `used`              TINYINT         NOT NULL DEFAULT 0 COMMENT '是否已使用：0未用 1已用，防重放',
  `send_count`        INT             NOT NULL DEFAULT 1 COMMENT '同 target+scene 的发送次数，用于限流',
  `verify_fail_count` INT             NOT NULL DEFAULT 0 COMMENT '校验失败次数，超限作废防暴力猜码',
  `expires_at`        DATETIME        NOT NULL COMMENT '过期时间，通常 5-10 分钟',
  `created_at`        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '签发时间',
  PRIMARY KEY (`id`),
  KEY `idx_code_target_scene` (`target`, `scene`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='邮箱/短信验证码表';


-- ---------------------------------------------------------------------
-- 三、权限体系域（6 张）
-- ---------------------------------------------------------------------

-- 8. 角色表
CREATE TABLE IF NOT EXISTS `role` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '角色主键',
  `code`        VARCHAR(32)     NOT NULL COMMENT '角色编码：registered/editor/kb_admin/sys_admin，代码按编码判断',
  `name`        VARCHAR(64)     NOT NULL COMMENT '角色显示名：注册用户/编辑/知识库管理员/系统管理员',
  `scope`       TINYINT         NOT NULL DEFAULT 0 COMMENT '作用域：0全局角色 1知识库内角色',
  `description` VARCHAR(255)    NULL     COMMENT '角色职责说明',
  `is_system`   TINYINT         NOT NULL DEFAULT 0 COMMENT '是否内置角色：1不允许删除改名',
  `created_at`  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_role_code` (`code`),
  KEY `idx_role_scope` (`scope`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色表';

-- 9. 权限点表
CREATE TABLE IF NOT EXISTS `permission` (
  `id`          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '权限点主键',
  `code`        VARCHAR(64)     NOT NULL COMMENT '权限点编码，如 document:upload、kb:manage、user:manage',
  `name`        VARCHAR(64)     NOT NULL COMMENT '权限名称：上传文档 / 管理知识库 / 管理用户',
  `module`      VARCHAR(32)     NOT NULL COMMENT '所属模块：document/kb/chat/user/agent/model',
  `action`      VARCHAR(32)     NOT NULL COMMENT '动作类型：view/create/update/delete/manage',
  `description` VARCHAR(255)    NULL     COMMENT '权限说明，写清能做什么，供配置界面展示',
  `created_at`  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_permission_code` (`code`),
  KEY `idx_permission_module` (`module`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='权限点表';

-- 10. 用户-角色关联表
CREATE TABLE IF NOT EXISTS `user_role` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关联记录主键',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '关联用户 ID；用户删除后授权自动清理',
  `role_id`    BIGINT UNSIGNED NOT NULL COMMENT '关联角色 ID',
  `granted_by` BIGINT UNSIGNED NULL     COMMENT '授权操作人 ID，审计谁给谁授的权',
  `granted_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '授权时间',
  `expires_at` DATETIME        NULL     COMMENT '授权到期时间，支撑临时授权；NULL 表示永久有效',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_role` (`user_id`, `role_id`),
  KEY `idx_user_role_role` (`role_id`),
  CONSTRAINT `fk_user_role_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_user_role_role` FOREIGN KEY (`role_id`) REFERENCES `role` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_user_role_grantor` FOREIGN KEY (`granted_by`) REFERENCES `user_login` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户-角色关联表';

-- 11. 角色-权限关联表
CREATE TABLE IF NOT EXISTS `role_permission` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关联记录主键',
  `role_id`       BIGINT UNSIGNED NOT NULL COMMENT '关联角色 ID；角色删除后授权自动清理',
  `permission_id` BIGINT UNSIGNED NOT NULL COMMENT '关联权限点 ID',
  `created_at`    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '授权时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_role_permission` (`role_id`, `permission_id`),
  KEY `idx_role_perm_permission` (`permission_id`),
  CONSTRAINT `fk_role_perm_role` FOREIGN KEY (`role_id`) REFERENCES `role` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_role_perm_permission` FOREIGN KEY (`permission_id`) REFERENCES `permission` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色-权限关联表';

-- 12. 知识库表：数据权限的对象
CREATE TABLE IF NOT EXISTS `knowledge_base` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '知识库主键',
  `name`            VARCHAR(128)    NOT NULL COMMENT '知识库名称',
  `description`     VARCHAR(512)    NULL     COMMENT '描述：这个库收录什么范围的资料',
  `owner_id`        BIGINT UNSIGNED NOT NULL COMMENT '所有者 ID，拥有该库的管理权限',
  `visibility`      TINYINT         NOT NULL DEFAULT 0 COMMENT '默认可见性：0私有 1指定用户 2全部注册用户',
  `embedding_model` VARCHAR(64)     NULL     COMMENT '本库使用的嵌入模型；更换模型必须重建索引，否则新旧向量不可比',
  `chunk_size`      INT             NOT NULL DEFAULT 500 COMMENT '切片长度（字符数）',
  `chunk_overlap`   INT             NOT NULL DEFAULT 50 COMMENT '切片重叠长度，防止答案被切断在边界',
  `doc_count`       INT             NOT NULL DEFAULT 0 COMMENT '文档数缓存，避免列表页对每行做 count(*)',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  `deleted_at`      DATETIME        NULL     COMMENT '软删除时间，NULL 表示未删除',
  PRIMARY KEY (`id`),
  KEY `idx_kb_owner` (`owner_id`),
  KEY `idx_kb_visibility` (`visibility`),
  CONSTRAINT `fk_kb_owner` FOREIGN KEY (`owner_id`) REFERENCES `user_login` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='知识库表';

-- 13. 用户-知识库授权关联表：数据权限
CREATE TABLE IF NOT EXISTS `user_knowledge_base` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '关联记录主键',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '被授权用户 ID；用户删除后授权自动清理',
  `kb_id`      BIGINT UNSIGNED NOT NULL COMMENT '被授权知识库 ID；知识库删除后授权自动清理',
  `perm_level` TINYINT         NOT NULL DEFAULT 1 COMMENT '库内权限：1只读 2可写 3管理',
  `granted_by` BIGINT UNSIGNED NULL     COMMENT '授权操作人 ID，审计用',
  `created_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '授权时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_kb` (`user_id`, `kb_id`),
  KEY `idx_ukb_kb` (`kb_id`),
  CONSTRAINT `fk_ukb_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ukb_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_ukb_grantor` FOREIGN KEY (`granted_by`) REFERENCES `user_login` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户-知识库授权关联表';


-- ---------------------------------------------------------------------
-- 四、知识库与对话域（6 张）
-- ---------------------------------------------------------------------

-- 14. 文档表
CREATE TABLE IF NOT EXISTS `document` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '文档主键',
  `kb_id`        BIGINT UNSIGNED NOT NULL COMMENT '所属知识库 ID；库删除时文档一并清理',
  `owner_id`     BIGINT UNSIGNED NOT NULL COMMENT '上传者 ID：可写级别的用户只能删除自己上传的文档',
  `name`         VARCHAR(255)    NOT NULL COMMENT '原始文件名，用于引用展示',
  `ext`          VARCHAR(16)     NULL     COMMENT '扩展名：pdf/docx/md/txt，决定用哪个解析器',
  `size`         BIGINT          NULL     COMMENT '文件字节数',
  `file_hash`    CHAR(64)        NULL     COMMENT '文件内容 SHA-256，配合 kb_id 实现同库去重',
  `storage_path` VARCHAR(512)    NULL     COMMENT '相对 storage/uploads 的存储路径，便于整体搬迁',
  `source_type`  TINYINT         NOT NULL DEFAULT 1 COMMENT '来源：1本地上传 2网页抓取 3手工录入',
  `status`       VARCHAR(16)     NOT NULL DEFAULT 'pending' COMMENT '解析状态：pending/parsing/indexing/ready/failed',
  `error_msg`    VARCHAR(512)    NULL     COMMENT '失败原因，可直接展示给用户',
  `chunk_count`  INT             NOT NULL DEFAULT 0 COMMENT '切片数量，索引完成后回填',
  `page_count`   INT             NULL     COMMENT '页数（PDF/Word），用于引用定位与进度展示',
  `language`     VARCHAR(16)     NULL     COMMENT '语种：zh/en，影响分词与提示词选择',
  `visibility`   TINYINT         NOT NULL DEFAULT 0 COMMENT '文档级可见性：0跟随知识库 1仅自己可见',
  `created_at`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间（上传时间）',
  `updated_at`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，状态流转时自动刷新',
  `deleted_at`   DATETIME        NULL     COMMENT '软删除时间，NULL 表示未删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_doc_kb_hash` (`kb_id`, `file_hash`),
  KEY `idx_doc_kb_status` (`kb_id`, `status`),
  KEY `idx_doc_owner` (`owner_id`),
  CONSTRAINT `fk_doc_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_doc_owner` FOREIGN KEY (`owner_id`) REFERENCES `user_login` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档表';

-- 15. 切片表
CREATE TABLE IF NOT EXISTS `chunk` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '切片主键',
  `document_id`   BIGINT UNSIGNED NOT NULL COMMENT '所属文档 ID；文档删除时切片一并清理',
  `kb_id`         BIGINT UNSIGNED NOT NULL COMMENT '所属知识库 ID（冗余字段），让按库检索免于 join 文档表',
  `seq`           INT             NOT NULL COMMENT '切片在文档内的顺序号，用于取前后文扩展上下文',
  `content`       TEXT            NOT NULL COMMENT '切片正文，检索命中后直接进提示词',
  `content_hash`  CHAR(64)        NULL     COMMENT '切片内容 SHA-256，支撑增量更新：内容没变就跳过重新向量化',
  `token_count`   INT             NULL     COMMENT 'token 数，拼提示词时用于控制总预算，避免超模型上下文',
  `embedding`     BLOB            NULL     COMMENT '向量（float32 二进制）；改用独立向量库时此列为空',
  `embedding_dim` INT             NULL     COMMENT '向量维度，换嵌入模型后据此识别需要重建的切片',
  `meta`          JSON            NULL     COMMENT '元数据：页码、标题层级、字符偏移，用于引用定位与上下文拼接',
  `created_at`    DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_chunk_document` (`document_id`, `seq`),
  KEY `idx_chunk_kb` (`kb_id`),
  KEY `idx_chunk_content_hash` (`content_hash`),
  CONSTRAINT `fk_chunk_doc` FOREIGN KEY (`document_id`) REFERENCES `document` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_chunk_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='文档切片表';

-- 16. 对话会话表
CREATE TABLE IF NOT EXISTS `chat_session` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '会话主键',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '会话归属用户，用户只能看到自己的会话；一对多用外键列而非关联表',
  `kb_id`      BIGINT UNSIGNED NULL     COMMENT '限定检索的知识库 ID；为空表示通用问答，不限定范围',
  `title`      VARCHAR(128)    NULL     COMMENT '会话标题，首轮提问后由模型或截断规则自动生成',
  `msg_count`  INT             NOT NULL DEFAULT 0 COMMENT '消息数缓存，避免列表页逐行统计',
  `model`      VARCHAR(64)     NULL     COMMENT '本会话使用的对话模型，便于回溯答案由哪个模型生成',
  `created_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '最后活跃时间，会话列表按此倒序',
  `deleted_at` DATETIME        NULL     COMMENT '软删除时间，NULL 表示未删除',
  PRIMARY KEY (`id`),
  KEY `idx_session_user_time` (`user_id`, `updated_at`),
  KEY `idx_session_kb` (`kb_id`),
  CONSTRAINT `fk_session_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_session_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话会话表';

-- 17. 对话消息表
CREATE TABLE IF NOT EXISTS `message` (
  `id`                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '消息主键',
  `session_id`        BIGINT UNSIGNED NOT NULL COMMENT '所属会话 ID；会话删除时消息一并清理',
  `user_id`           BIGINT UNSIGNED NOT NULL COMMENT '归属用户 ID（冗余），让用户维度统计免于 join 会话表',
  `role`              VARCHAR(16)     NOT NULL COMMENT '角色：user提问 / assistant回答 / system系统 / tool工具返回',
  `content`           MEDIUMTEXT      NOT NULL COMMENT '消息正文',
  `citations`         JSON            NULL     COMMENT '引用数组：文档ID、文档名、页码、切片ID、原文片段，用于渲染引用卡片',
  `prompt_tokens`     INT             NULL     COMMENT '提示词 token 数，用于成本核算',
  `completion_tokens` INT             NULL     COMMENT '生成 token 数，用于成本核算',
  `total_tokens`      INT             NULL     COMMENT '合计 token 数',
  `latency_ms`        INT             NULL     COMMENT '端到端耗时毫秒，用于性能定位',
  `model`             VARCHAR(64)     NULL     COMMENT '实际响应的模型名，追溯答案来源',
  `status`            TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1完成 2生成中 3失败 4用户中止',
  `error_msg`         VARCHAR(512)    NULL     COMMENT '失败原因',
  `created_at`        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_msg_session` (`session_id`, `id`),
  KEY `idx_msg_user` (`user_id`, `created_at`),
  CONSTRAINT `fk_msg_session` FOREIGN KEY (`session_id`) REFERENCES `chat_session` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_msg_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='对话消息表';

-- 18. 答案反馈表
CREATE TABLE IF NOT EXISTS `chat_feedback` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `message_id` BIGINT UNSIGNED NOT NULL COMMENT '被评价的回答消息 ID',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '评价用户 ID',
  `rating`     TINYINT         NOT NULL COMMENT '评价：1有用 -1无用',
  `reason`     VARCHAR(255)    NULL     COMMENT '无用原因：答非所问 / 资料里没有 / 引用错误 / 内容过时',
  `created_at` DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '评价时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_feedback_msg_user` (`message_id`, `user_id`),
  KEY `idx_feedback_rating` (`rating`, `created_at`),
  CONSTRAINT `fk_feedback_msg` FOREIGN KEY (`message_id`) REFERENCES `message` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_feedback_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='答案反馈表';

-- 19. 检索日志表
CREATE TABLE IF NOT EXISTS `retrieval_log` (
  `id`              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `session_id`      BIGINT UNSIGNED NULL     COMMENT '所属会话 ID；会话删除后日志保留，用于长期效果分析',
  `message_id`      BIGINT UNSIGNED NULL     COMMENT '对应的回答消息 ID，便于从一条差评反查当时的检索结果',
  `user_id`         BIGINT UNSIGNED NULL     COMMENT '发起检索的用户 ID，用于按用户维度分析提问质量',
  `kb_id`           BIGINT UNSIGNED NULL     COMMENT '检索范围限定的知识库 ID；为空表示未限定',
  `query`           TEXT            NOT NULL COMMENT '用户原始问题，原样记录便于复现',
  `rewritten_query` TEXT            NULL     COMMENT '多轮改写后真正用于检索的语句；调优时必须能看到它',
  `top_k`           INT             NULL     COMMENT '本次设置的召回数量',
  `hit_chunk_ids`   JSON            NULL     COMMENT '命中的切片 ID 列表，按相似度倒序',
  `scores`          JSON            NULL     COMMENT '与 hit_chunk_ids 对应的相似度分数',
  `rerank_used`     TINYINT         NOT NULL DEFAULT 0 COMMENT '是否经过重排：0否 1是，用于评估重排收益',
  `latency_ms`      INT             NULL     COMMENT '检索耗时毫秒，用于判断是否需要加缓存',
  `created_at`      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '检索时间',
  PRIMARY KEY (`id`),
  KEY `idx_retrieval_kb_time` (`kb_id`, `created_at`),
  KEY `idx_retrieval_session` (`session_id`),
  CONSTRAINT `fk_retrieval_session` FOREIGN KEY (`session_id`) REFERENCES `chat_session` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_retrieval_msg` FOREIGN KEY (`message_id`) REFERENCES `message` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_retrieval_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_retrieval_kb` FOREIGN KEY (`kb_id`) REFERENCES `knowledge_base` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='检索日志表';


-- ---------------------------------------------------------------------
-- 五、Agent 与模型域（3 张）
-- ---------------------------------------------------------------------

-- 20. Agent 执行轨迹表
CREATE TABLE IF NOT EXISTS `agent_run` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `session_id`   BIGINT UNSIGNED NOT NULL COMMENT '所属会话 ID',
  `user_id`      BIGINT UNSIGNED NOT NULL COMMENT '发起用户 ID（冗余），便于用户维度统计与配额控制',
  `message_id`   BIGINT UNSIGNED NULL     COMMENT '最终产出的回答消息 ID，把轨迹与用户看到的内容对应起来',
  `goal`         VARCHAR(512)    NULL     COMMENT '本次要达成的目标（通常是用户的问题）',
  `status`       TINYINT         NOT NULL DEFAULT 1 COMMENT '状态：1进行中 2成功 3失败 4超步数中止',
  `step_count`   INT             NOT NULL DEFAULT 0 COMMENT '实际步数，用于发现循环调用与优化提示词',
  `trace`        JSON            NULL     COMMENT '每步轨迹数组：工具名、入参、出参摘要、耗时、token 数',
  `total_tokens` INT             NULL     COMMENT '本次运行总 token 数，Agent 是成本大户',
  `latency_ms`   INT             NULL     COMMENT '端到端耗时毫秒',
  `error_msg`    VARCHAR(512)    NULL     COMMENT '失败原因',
  `created_at`   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '开始时间',
  PRIMARY KEY (`id`),
  KEY `idx_agent_run_session` (`session_id`),
  KEY `idx_agent_run_user_time` (`user_id`, `created_at`),
  CONSTRAINT `fk_agent_run_session` FOREIGN KEY (`session_id`) REFERENCES `chat_session` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_agent_run_user` FOREIGN KEY (`user_id`) REFERENCES `user_login` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_agent_run_msg` FOREIGN KEY (`message_id`) REFERENCES `message` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent 执行轨迹表';

-- 21. Agent 工具注册表
CREATE TABLE IF NOT EXISTS `agent_tool` (
  `id`                 BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `code`               VARCHAR(64)     NOT NULL COMMENT '工具编码：kb_search / sql_query / http_call / calculator',
  `name`               VARCHAR(64)     NOT NULL COMMENT '给模型看的函数名，需与代码中注册的实现一致',
  `description`        VARCHAR(512)    NULL     COMMENT '工具说明，直接进提示词；写清什么场景该用它，模型才会正确选择',
  `params_schema`      JSON            NULL     COMMENT '入参 JSON Schema，既供模型生成参数，也用于调用前校验',
  `enabled`            TINYINT         NOT NULL DEFAULT 1 COMMENT '是否启用：0关闭 1启用，用于灰度或紧急下线',
  `require_permission` VARCHAR(64)     NULL     COMMENT '调用该工具所需的权限点编码，对应 permission.code；为空表示无需权限',
  `created_at`         DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`         DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_agent_tool_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='Agent 工具注册表';

-- 22. 模型接入配置表
CREATE TABLE IF NOT EXISTS `llm_provider` (
  `id`                BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `purpose`           TINYINT         NOT NULL DEFAULT 1 COMMENT '用途：1对话模型 2嵌入模型 3重排模型',
  `provider`          VARCHAR(32)     NOT NULL COMMENT '厂商：openai / deepseek / qwen / ollama',
  `model`             VARCHAR(64)     NOT NULL COMMENT '模型名，如 deepseek-chat、bge-small-zh-v1.5',
  `api_base`          VARCHAR(255)    NULL     COMMENT '接口地址；本地 Ollama 填 http://127.0.0.1:11434',
  `api_key_encrypted` VARCHAR(512)    NULL     COMMENT 'API Key 的 AES 密文，绝不存明文；本地模型可为空',
  `dimension`         INT             NULL     COMMENT '向量维度，仅嵌入模型使用；与 chunk.embedding_dim 对应校验',
  `is_default`        TINYINT         NOT NULL DEFAULT 0 COMMENT '是否为该用途的默认模型：0否 1是',
  `enabled`           TINYINT         NOT NULL DEFAULT 1 COMMENT '是否启用：0关闭 1启用',
  `remark`            VARCHAR(255)    NULL     COMMENT '备注：限流额度、计费方式等',
  `created_at`        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at`        DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间，由数据库自动刷新',
  PRIMARY KEY (`id`),
  KEY `idx_llm_purpose_default` (`purpose`, `is_default`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='模型接入配置表';


-- =====================================================================
-- 重建（清空数据）脚本 —— 仅开发环境使用，注意会丢数据！
-- 按外键依赖的反序删除：
--
-- SET FOREIGN_KEY_CHECKS = 0;
-- DROP TABLE IF EXISTS `llm_provider`, `agent_tool`, `agent_run`,
--   `retrieval_log`, `chat_feedback`, `message`, `chat_session`,
--   `chunk`, `document`, `user_knowledge_base`, `knowledge_base`,
--   `role_permission`, `user_role`, `permission`, `role`,
--   `verify_code`, `user_login_log`, `user_token`,
--   `user_info`, `user_platform`, `user_credential`, `user_login`;
-- SET FOREIGN_KEY_CHECKS = 1;
-- =====================================================================
