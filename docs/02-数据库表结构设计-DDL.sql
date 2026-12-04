-- =============================================================================
-- 中小微连锁零售 SaaS 收银后台系统 —— 核心业务表结构（Phase 1）
-- 数据库：MySQL 8.0.30+
-- 字符集：utf8mb4 / utf8mb4_0900_ai_ci
-- 版本：V1.1（已确认：独立 Schema、允许负库存、促销叠加、本期含批发与 O2O）
-- -----------------------------------------------------------------------------
-- 部署形态：独立 Schema（每租户一库）
--   平台库 retail_platform         ：sys_tenant、sys_permission（平台级元数据）
--   租户库模板 retail_tenant_template：其余 51 张业务表；开通租户时克隆为 tenant_{tenantNo}
--   所有业务表仍保留 tenant_id，作为 Schema 路由错误时的第二道防线。
-- -----------------------------------------------------------------------------
-- 设计约定
-- 1. 主键：统一使用 BIGINT UNSIGNED，业务写入时由雪花算法生成（DDL 保留自增便于造数）。
-- 2. 多租户：平台表放平台库；业务表放租户库且必须包含 tenant_id，作为联合索引首列；
--    唯一键必须包含 tenant_id。
-- 3. 门店：store_id = 0 表示总部/总部仓；此类外键不做物理约束，按逻辑外键处理。
-- 4. 金额：DECIMAL(14,2)；单价/成本：DECIMAL(12,4)；数量：DECIMAL(14,3)；
--    比率/折扣：DECIMAL(5,2)（如 88.00 表示 88 折）。
-- 5. 外键策略：仅在同一 Schema 内、核心主数据之间建物理外键；跨 Schema（如租户库→
--    平台库 sys_tenant/sys_permission）一律使用逻辑外键，避免独立实例部署失败。
-- 6. 逻辑删除：deleted = 0 未删除 / 1 已删除；业务查询必须带 deleted = 0。
-- 7. 所有表均含 created_by / created_at / updated_by / updated_at / version。
-- =============================================================================

CREATE DATABASE IF NOT EXISTS `retail_platform`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

CREATE DATABASE IF NOT EXISTS `retail_tenant_template`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE `retail_platform`;

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- =============================================================================
-- 一、平台与租户
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. sys_tenant 租户表（平台级，不含 tenant_id）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_tenant`;
CREATE TABLE `sys_tenant` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（租户ID）',
  `tenant_no` VARCHAR(32) NOT NULL COMMENT '租户编码，平台内唯一',
  `tenant_name` VARCHAR(100) NOT NULL COMMENT '租户名称（企业/连锁品牌名）',
  `contact_name` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '联系人姓名',
  `contact_phone` VARCHAR(20) NOT NULL DEFAULT '' COMMENT '联系人手机号',
  `industry` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '所属行业：便利店/超市/专卖店等',
  `package_code` VARCHAR(32) NOT NULL DEFAULT 'BASIC' COMMENT '套餐编码：BASIC/PRO/FLAGSHIP',
  `isolation_mode` TINYINT NOT NULL DEFAULT 2 COMMENT '隔离模式：1-共享库共享表(仅体验) 2-独立Schema(默认) 3-独立实例',
  `schema_name` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '租户独立Schema名称，如tenant_10086（默认策略，开通时必填）',
  `max_store_count` INT NOT NULL DEFAULT 10 COMMENT '授权门店数上限',
  `max_user_count` INT NOT NULL DEFAULT 50 COMMENT '授权账号数上限',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '租户状态：0-待开通 1-正常 2-宽限期只读 3-停用 4-已归档',
  `expire_at` DATE DEFAULT NULL COMMENT '服务到期日期',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID（平台管理员）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_no` (`tenant_no`),
  KEY `idx_tenant_status` (`status`, `expire_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='租户表（平台级）';

-- =============================================================================
-- 以下为租户库模板 retail_tenant_template（开通时克隆至 tenant_{tenantNo}）
-- =============================================================================
USE `retail_tenant_template`;

-- -----------------------------------------------------------------------------
-- 2. sys_store_area 门店区域表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_store_area`;
CREATE TABLE `sys_store_area` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `parent_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '父区域ID，0表示顶级',
  `area_code` VARCHAR(32) NOT NULL COMMENT '区域编码',
  `area_name` VARCHAR(64) NOT NULL COMMENT '区域名称',
  `area_level` TINYINT NOT NULL DEFAULT 1 COMMENT '层级：1-大区 2-城市 3-片区',
  `sort_no` INT NOT NULL DEFAULT 0 COMMENT '排序号',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_area_code` (`tenant_id`, `area_code`),
  KEY `idx_tenant_parent` (`tenant_id`, `parent_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店区域表';

-- -----------------------------------------------------------------------------
-- 3. sys_store 门店表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_store`;
CREATE TABLE `sys_store` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（门店ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_no` VARCHAR(32) NOT NULL COMMENT '门店编码，租户内唯一，用于单据号前缀',
  `store_name` VARCHAR(100) NOT NULL COMMENT '门店名称',
  `area_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '所属区域ID，关联sys_store_area.id（逻辑外键）',
  `store_type` TINYINT NOT NULL DEFAULT 1 COMMENT '门店类型：1-直营 2-加盟 3-联营',
  `manage_level` TINYINT NOT NULL DEFAULT 2 COMMENT '管理层级：1-总部 2-门店',
  `address` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '详细地址',
  `longitude` DECIMAL(10,6) DEFAULT NULL COMMENT '经度',
  `latitude` DECIMAL(10,6) DEFAULT NULL COMMENT '纬度',
  `contact_name` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '店长/联系人姓名',
  `contact_phone` VARCHAR(20) NOT NULL DEFAULT '' COMMENT '联系电话',
  `business_hours` VARCHAR(100) NOT NULL DEFAULT '00:00-24:00' COMMENT '营业时间，如08:00-22:00',
  `open_date` DATE DEFAULT NULL COMMENT '开业日期',
  `price_template_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '价格模板ID（预留）',
  `allow_negative_stock` TINYINT NOT NULL DEFAULT 1 COMMENT '是否允许负库存销售：1-允许（默认）0-禁止',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '门店状态：1-营业中 2-筹备中 3-暂停营业 4-已关闭',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_store_no` (`tenant_id`, `store_no`),
  KEY `idx_tenant_area_status` (`tenant_id`, `area_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店表';

-- -----------------------------------------------------------------------------
-- 4. sys_user 操作员表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_user`;
CREATE TABLE `sys_user` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（用户ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '所属门店ID，0-总部；关联sys_store.id（逻辑外键）',
  `user_no` VARCHAR(32) DEFAULT NULL COMMENT '员工工号，租户内唯一（允许为空，空值不参与唯一校验）',
  `username` VARCHAR(64) NOT NULL COMMENT '登录账号，租户内唯一',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希（BCrypt/Argon2）',
  `real_name` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '真实姓名',
  `phone` VARCHAR(20) NOT NULL DEFAULT '' COMMENT '手机号',
  `email` VARCHAR(100) NOT NULL DEFAULT '' COMMENT '邮箱',
  `avatar_url` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '头像地址',
  `user_type` TINYINT NOT NULL DEFAULT 3 COMMENT '用户类型：1-平台管理员 2-总部人员 3-门店人员',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-正常 2-停用 3-锁定',
  `login_fail_count` INT NOT NULL DEFAULT 0 COMMENT '连续登录失败次数',
  `locked_until` DATETIME DEFAULT NULL COMMENT '锁定截止时间',
  `last_login_at` DATETIME DEFAULT NULL COMMENT '最后登录时间',
  `last_login_ip` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '最后登录IP',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_username` (`tenant_id`, `username`),
  UNIQUE KEY `uk_tenant_user_no` (`tenant_id`, `user_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='操作员表';

-- -----------------------------------------------------------------------------
-- 5. sys_role 角色表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_role`;
CREATE TABLE `sys_role` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（角色ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `role_code` VARCHAR(64) NOT NULL COMMENT '角色编码：PLATFORM_ADMIN/HQ_OPERATOR/STORE_MANAGER/CASHIER',
  `role_name` VARCHAR(64) NOT NULL COMMENT '角色名称',
  `role_type` TINYINT NOT NULL DEFAULT 2 COMMENT '角色类型：1-平台预置 2-租户自建',
  `data_scope` TINYINT NOT NULL DEFAULT 4 COMMENT '数据范围：1-全租户 2-总部 3-指定门店 4-本店 5-本人',
  `is_builtin` TINYINT NOT NULL DEFAULT 0 COMMENT '是否内置角色：1-是（不可删除）0-否',
  `sort_no` INT NOT NULL DEFAULT 0 COMMENT '排序号',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_role_code` (`tenant_id`, `role_code`),
  KEY `idx_tenant_status` (`tenant_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='角色表';

-- =============================================================================
-- 平台库：全局权限元数据
-- =============================================================================
USE `retail_platform`;

-- -----------------------------------------------------------------------------
-- 6. sys_permission 权限/菜单表（平台级，全局元数据，不含 tenant_id）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_permission`;
CREATE TABLE `sys_permission` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（权限ID）',
  `parent_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '父权限ID，0表示根节点',
  `perm_code` VARCHAR(100) NOT NULL COMMENT '权限码，如 retail:price:approve',
  `perm_name` VARCHAR(64) NOT NULL COMMENT '权限/菜单名称',
  `perm_type` TINYINT NOT NULL DEFAULT 2 COMMENT '权限类型：1-目录 2-菜单 3-按钮 4-接口',
  `client_type` TINYINT NOT NULL DEFAULT 3 COMMENT '适用端：1-总部端 2-门店端 3-通用',
  `route_path` VARCHAR(200) NOT NULL DEFAULT '' COMMENT '前端路由地址',
  `component` VARCHAR(200) NOT NULL DEFAULT '' COMMENT '前端组件路径',
  `icon` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '菜单图标',
  `api_path` VARCHAR(200) NOT NULL DEFAULT '' COMMENT '后端接口路径（perm_type=4时使用）',
  `http_method` VARCHAR(10) NOT NULL DEFAULT '' COMMENT 'HTTP方法：GET/POST/PUT/DELETE',
  `sort_no` INT NOT NULL DEFAULT 0 COMMENT '排序号',
  `visible` TINYINT NOT NULL DEFAULT 1 COMMENT '菜单是否可见：1-可见 0-隐藏',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_perm_code` (`perm_code`),
  KEY `idx_parent_sort` (`parent_id`, `sort_no`),
  KEY `idx_client_type` (`client_type`, `perm_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='权限菜单表（平台级）';

USE `retail_tenant_template`;

-- -----------------------------------------------------------------------------
-- 7. sys_user_role 用户角色关联表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_user_role`;
CREATE TABLE `sys_user_role` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `user_id` BIGINT UNSIGNED NOT NULL COMMENT '用户ID，关联sys_user.id',
  `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色ID，关联sys_role.id',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_user_role` (`tenant_id`, `user_id`, `role_id`),
  KEY `idx_tenant_role` (`tenant_id`, `role_id`),
  CONSTRAINT `fk_ur_user` FOREIGN KEY (`user_id`) REFERENCES `sys_user` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_ur_role` FOREIGN KEY (`role_id`) REFERENCES `sys_role` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='用户角色关联表';

-- -----------------------------------------------------------------------------
-- 8. sys_role_permission 角色权限关联表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_role_permission`;
CREATE TABLE `sys_role_permission` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色ID，关联sys_role.id',
  `permission_id` BIGINT UNSIGNED NOT NULL COMMENT '权限ID，关联sys_permission.id',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_role_perm` (`tenant_id`, `role_id`, `permission_id`),
  KEY `idx_tenant_perm` (`tenant_id`, `permission_id`),
  CONSTRAINT `fk_rp_role` FOREIGN KEY (`role_id`) REFERENCES `sys_role` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='角色权限关联表';

-- -----------------------------------------------------------------------------
-- 9. sys_role_store_scope 角色门店数据范围表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_role_store_scope`;
CREATE TABLE `sys_role_store_scope` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `role_id` BIGINT UNSIGNED NOT NULL COMMENT '角色ID，关联sys_role.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '授权门店ID，0表示全部门店；0不做物理外键，按逻辑外键处理',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_role_store` (`tenant_id`, `role_id`, `store_id`),
  KEY `idx_tenant_store` (`tenant_id`, `store_id`),
  CONSTRAINT `fk_rss_role` FOREIGN KEY (`role_id`) REFERENCES `sys_role` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='角色门店数据范围表';

-- -----------------------------------------------------------------------------
-- 10. sys_dict_item 通用资料字典表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_dict_item`;
CREATE TABLE `sys_dict_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '租户ID，0表示平台全局字典',
  `dict_type` VARCHAR(64) NOT NULL COMMENT '字典类型，如 PAY_METHOD/UNIT/STORE_TYPE',
  `dict_code` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '字典项编码',
  `dict_label` VARCHAR(100) NOT NULL COMMENT '字典项显示名称',
  `dict_value` VARCHAR(100) NOT NULL COMMENT '字典项值',
  `sort_no` INT NOT NULL DEFAULT 0 COMMENT '排序号',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_dict_value` (`tenant_id`, `dict_type`, `dict_value`),
  KEY `idx_tenant_type` (`tenant_id`, `dict_type`, `sort_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='通用资料字典表';

-- -----------------------------------------------------------------------------
-- 11. sys_operation_log 操作日志表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sys_operation_log`;
CREATE TABLE `sys_operation_log` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '操作门店ID，0-总部',
  `user_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '操作人ID（逻辑外键）',
  `user_name` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '操作人姓名快照',
  `module` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '业务模块',
  `action` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '操作动作：新增/修改/删除/审核/导出',
  `request_uri` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '请求地址',
  `http_method` VARCHAR(10) NOT NULL DEFAULT '' COMMENT '请求方法',
  `request_param` MEDIUMTEXT COMMENT '请求参数（敏感字段脱敏）',
  `response_code` VARCHAR(32) NOT NULL DEFAULT '' COMMENT '响应码',
  `biz_no` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '关联业务单号',
  `before_value` TEXT COMMENT '变更前值（JSON）',
  `after_value` TEXT COMMENT '变更后值（JSON）',
  `ip` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '客户端IP',
  `user_agent` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '浏览器UA',
  `cost_ms` INT NOT NULL DEFAULT 0 COMMENT '耗时（毫秒）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_tenant_created` (`tenant_id`, `created_at`),
  KEY `idx_tenant_user` (`tenant_id`, `user_id`, `created_at`),
  KEY `idx_tenant_biz_no` (`tenant_id`, `biz_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='操作日志表';

-- =============================================================================
-- 二、商品、价格与促销
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 12. pms_category 商品分类表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_category`;
CREATE TABLE `pms_category` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `parent_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '父分类ID，0表示一级分类',
  `category_code` VARCHAR(32) NOT NULL COMMENT '分类编码',
  `category_name` VARCHAR(64) NOT NULL COMMENT '分类名称',
  `category_level` TINYINT NOT NULL DEFAULT 1 COMMENT '分类层级：1/2/3',
  `is_leaf` TINYINT NOT NULL DEFAULT 1 COMMENT '是否末级：1-是 0-否',
  `sort_no` INT NOT NULL DEFAULT 0 COMMENT '排序号',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_category_code` (`tenant_id`, `category_code`),
  KEY `idx_tenant_parent_sort` (`tenant_id`, `parent_id`, `sort_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='商品分类表';

-- -----------------------------------------------------------------------------
-- 13. pms_product 商品档案表（总部统一维护）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_product`;
CREATE TABLE `pms_product` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（商品ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `product_no` VARCHAR(32) NOT NULL COMMENT '商品编码，租户内唯一',
  `product_name` VARCHAR(200) NOT NULL COMMENT '商品名称',
  `category_id` BIGINT UNSIGNED NOT NULL COMMENT '分类ID，关联pms_category.id',
  `brand_name` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '品牌名称',
  `unit` VARCHAR(16) NOT NULL DEFAULT '件' COMMENT '基本单位：件/瓶/斤/袋',
  `spec` VARCHAR(100) NOT NULL DEFAULT '' COMMENT '规格描述，如500ml',
  `barcode` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '主条码',
  `base_purchase_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '总部基础进价',
  `retail_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '总部统一售价',
  `member_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '总部统一会员价',
  `tax_rate` DECIMAL(5,2) NOT NULL DEFAULT 0.00 COMMENT '税率（%）',
  `shelf_life_days` INT NOT NULL DEFAULT 0 COMMENT '保质期天数，0表示无保质期',
  `expiring_warn_days` INT NOT NULL DEFAULT 0 COMMENT '临期预警提前天数，0表示不预警',
  `is_new` TINYINT NOT NULL DEFAULT 0 COMMENT '是否新品：1-是 0-否',
  `image_url` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '商品主图地址',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '商品状态：0-草稿 1-待审核 2-在售 3-停售',
  `audit_status` TINYINT NOT NULL DEFAULT 0 COMMENT '审核状态：0-未提交 1-待审核 2-通过 3-驳回',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_product_no` (`tenant_id`, `product_no`),
  KEY `idx_tenant_category_status` (`tenant_id`, `category_id`, `status`),
  KEY `idx_tenant_barcode` (`tenant_id`, `barcode`),
  KEY `idx_tenant_name` (`tenant_id`, `product_name`),
  CONSTRAINT `fk_product_category` FOREIGN KEY (`category_id`) REFERENCES `pms_category` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='商品档案表';

-- -----------------------------------------------------------------------------
-- 14. pms_product_sku 商品SKU表（规格/口味做法）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_product_sku`;
CREATE TABLE `pms_product_sku` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（SKU ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT '商品ID，关联pms_product.id',
  `sku_no` VARCHAR(32) NOT NULL COMMENT 'SKU编码，租户内唯一',
  `sku_name` VARCHAR(100) NOT NULL DEFAULT '默认' COMMENT 'SKU名称（规格/口味，如大杯/微辣）',
  `barcode` VARCHAR(64) NOT NULL DEFAULT '' COMMENT 'SKU条码',
  `flavor_tags` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '口味做法标签，逗号分隔',
  `purchase_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT 'SKU进价',
  `retail_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT 'SKU统一售价',
  `member_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT 'SKU会员价',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_sku_no` (`tenant_id`, `sku_no`),
  UNIQUE KEY `uk_tenant_product_sku_name` (`tenant_id`, `product_id`, `sku_name`),
  KEY `idx_tenant_product` (`tenant_id`, `product_id`),
  KEY `idx_tenant_barcode` (`tenant_id`, `barcode`),
  CONSTRAINT `fk_sku_product` FOREIGN KEY (`product_id`) REFERENCES `pms_product` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='商品SKU表';

-- -----------------------------------------------------------------------------
-- 15. pms_product_store 门店商品配置表（总部下发关系）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_product_store`;
CREATE TABLE `pms_product_store` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID，关联sys_store.id',
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT '商品ID，关联pms_product.id',
  `sku_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT 'SKU ID，0表示商品级配置',
  `shelf_status` TINYINT NOT NULL DEFAULT 1 COMMENT '上架状态：1-上架 0-下架',
  `source` TINYINT NOT NULL DEFAULT 1 COMMENT '来源：1-总部下发 2-门店自建',
  `issued_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '下发人ID',
  `issued_at` DATETIME DEFAULT NULL COMMENT '下发时间',
  `off_shelf_reason` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '下架原因',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_store_product_sku` (`tenant_id`, `store_id`, `product_id`, `sku_id`),
  KEY `idx_tenant_store_shelf` (`tenant_id`, `store_id`, `shelf_status`),
  CONSTRAINT `fk_ps_product` FOREIGN KEY (`product_id`) REFERENCES `pms_product` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_ps_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店商品配置表';

-- -----------------------------------------------------------------------------
-- 16. pms_store_price 门店价格表（门店独立定价）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_store_price`;
CREATE TABLE `pms_store_price` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID，关联sys_store.id',
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT '商品ID，关联pms_product.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `retail_price` DECIMAL(12,2) NOT NULL COMMENT '门店零售价',
  `member_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '门店会员价',
  `discount_rate` DECIMAL(5,2) NOT NULL DEFAULT 100.00 COMMENT '门店折扣率（100=无折扣，88=88折）',
  `price_source` TINYINT NOT NULL DEFAULT 1 COMMENT '价格来源：1-总部统一 2-门店自设 3-调价单生效',
  `effective_from` DATETIME DEFAULT NULL COMMENT '生效开始时间',
  `effective_to` DATETIME DEFAULT NULL COMMENT '生效结束时间，NULL表示长期',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-生效 0-失效',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_store_sku` (`tenant_id`, `store_id`, `sku_id`),
  KEY `idx_tenant_product` (`tenant_id`, `product_id`),
  CONSTRAINT `fk_sp_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_sp_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店价格表';

-- -----------------------------------------------------------------------------
-- 17. pms_price_change 门店调价单主表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_price_change`;
CREATE TABLE `pms_price_change` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `change_no` VARCHAR(32) NOT NULL COMMENT '调价单号，租户内唯一',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '申请门店ID，关联sys_store.id',
  `change_type` TINYINT NOT NULL DEFAULT 1 COMMENT '调价类型：1-门店调价 2-总部调价',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0-草稿 1-待审核 2-已审核 3-已生效 4-已驳回 5-已取消',
  `apply_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '申请人ID',
  `apply_at` DATETIME DEFAULT NULL COMMENT '申请时间',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `audit_remark` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '审核意见',
  `effective_at` DATETIME DEFAULT NULL COMMENT '生效时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_change_no` (`tenant_id`, `change_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `status`),
  KEY `idx_tenant_apply_at` (`tenant_id`, `apply_at`),
  CONSTRAINT `fk_pc_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店调价单主表';

-- -----------------------------------------------------------------------------
-- 18. pms_price_change_item 门店调价单明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_price_change_item`;
CREATE TABLE `pms_price_change_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `change_id` BIGINT UNSIGNED NOT NULL COMMENT '调价单ID，关联pms_price_change.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `old_retail_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '原门店零售价',
  `new_retail_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '新门店零售价',
  `old_member_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '原会员价',
  `new_member_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '新会员价',
  `old_discount_rate` DECIMAL(5,2) NOT NULL DEFAULT 100.00 COMMENT '原折扣率',
  `new_discount_rate` DECIMAL(5,2) NOT NULL DEFAULT 100.00 COMMENT '新折扣率',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_change_sku` (`tenant_id`, `change_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_pci_change` FOREIGN KEY (`change_id`) REFERENCES `pms_price_change` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_pci_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店调价单明细表';

-- -----------------------------------------------------------------------------
-- 19. pms_promotion 促销计划表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_promotion`;
CREATE TABLE `pms_promotion` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `promo_no` VARCHAR(32) NOT NULL COMMENT '促销编号，租户内唯一',
  `promo_name` VARCHAR(100) NOT NULL COMMENT '促销名称',
  `promo_type` TINYINT NOT NULL COMMENT '促销类型：1-折扣 2-特价 3-满减 4-买赠 5-第二件半价',
  `biz_type` TINYINT NOT NULL DEFAULT 1 COMMENT '业务类型：1-零售 2-批发（两类促销互不串用）',
  `apply_scope` TINYINT NOT NULL DEFAULT 1 COMMENT '适用范围：1-全部门店 2-指定门店',
  `start_at` DATETIME NOT NULL COMMENT '开始时间',
  `end_at` DATETIME NOT NULL COMMENT '结束时间',
  `priority` INT NOT NULL DEFAULT 0 COMMENT '优先级，数值越大越优先',
  `stackable` TINYINT NOT NULL DEFAULT 1 COMMENT '是否可与会员折扣叠加：1-是（本期默认）0-否',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0-草稿 1-待审核 2-进行中 3-已结束 4-已停用',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_promo_no` (`tenant_id`, `promo_no`),
  KEY `idx_tenant_biz_status_time` (`tenant_id`, `biz_type`, `status`, `start_at`, `end_at`),
  KEY `idx_tenant_scope` (`tenant_id`, `apply_scope`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='促销计划表';

-- -----------------------------------------------------------------------------
-- 20. pms_promotion_store 促销适用门店表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_promotion_store`;
CREATE TABLE `pms_promotion_store` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `promotion_id` BIGINT UNSIGNED NOT NULL COMMENT '促销ID，关联pms_promotion.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '适用门店ID，关联sys_store.id',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_promo_store` (`tenant_id`, `promotion_id`, `store_id`),
  KEY `idx_tenant_store` (`tenant_id`, `store_id`),
  CONSTRAINT `fk_pmps_promo` FOREIGN KEY (`promotion_id`) REFERENCES `pms_promotion` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_pmps_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='促销适用门店表';

-- -----------------------------------------------------------------------------
-- 21. pms_promotion_sku 促销商品明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_promotion_sku`;
CREATE TABLE `pms_promotion_sku` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `promotion_id` BIGINT UNSIGNED NOT NULL COMMENT '促销ID，关联pms_promotion.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT '参与促销的SKU ID，关联pms_product_sku.id',
  `promo_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '促销价（特价类型使用）',
  `discount_rate` DECIMAL(5,2) NOT NULL DEFAULT 100.00 COMMENT '促销折扣率（折扣类型使用）',
  `threshold_amount` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '满减门槛金额',
  `reduce_amount` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '满减金额',
  `gift_sku_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '赠品SKU ID（买赠类型使用）',
  `gift_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '赠品数量',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_promo_sku` (`tenant_id`, `promotion_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_pmpsku_promo` FOREIGN KEY (`promotion_id`) REFERENCES `pms_promotion` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_pmpsku_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='促销商品明细表';

-- -----------------------------------------------------------------------------
-- 22. pms_discount_code 折扣码方案表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `pms_discount_code`;
CREATE TABLE `pms_discount_code` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `code_no` VARCHAR(32) NOT NULL COMMENT '折扣码',
  `code_name` VARCHAR(100) NOT NULL DEFAULT '' COMMENT '折扣码名称',
  `promotion_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '关联促销ID（逻辑外键）',
  `code_type` TINYINT NOT NULL DEFAULT 1 COMMENT '类型：1-折扣 2-满减 3-兑换',
  `discount_value` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '折扣值（折扣为折扣率，满减为金额）',
  `total_qty` INT NOT NULL DEFAULT 0 COMMENT '发行总量，0表示不限',
  `used_qty` INT NOT NULL DEFAULT 0 COMMENT '已使用数量',
  `per_member_limit` INT NOT NULL DEFAULT 1 COMMENT '单会员使用次数上限',
  `valid_from` DATETIME NOT NULL COMMENT '有效期开始',
  `valid_to` DATETIME NOT NULL COMMENT '有效期结束',
  `store_scope` TINYINT NOT NULL DEFAULT 1 COMMENT '门店范围：1-全部门店 2-指定门店',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_code_no` (`tenant_id`, `code_no`),
  KEY `idx_tenant_status_valid` (`tenant_id`, `status`, `valid_from`, `valid_to`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='折扣码方案表';

-- =============================================================================
-- 三、采购、库存、盘点、调拨
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 23. sup_supplier 货商档案表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `sup_supplier`;
CREATE TABLE `sup_supplier` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（货商ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `supplier_no` VARCHAR(32) NOT NULL COMMENT '货商编码，租户内唯一',
  `supplier_name` VARCHAR(100) NOT NULL COMMENT '货商名称',
  `supplier_type` TINYINT NOT NULL DEFAULT 1 COMMENT '货商类型：1-经销 2-代销 3-联营',
  `contact_name` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '联系人',
  `contact_phone` VARCHAR(20) NOT NULL DEFAULT '' COMMENT '联系电话',
  `address` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '地址',
  `settle_type` TINYINT NOT NULL DEFAULT 1 COMMENT '结算方式：1-现结 2-月结 3-账期',
  `credit_days` INT NOT NULL DEFAULT 0 COMMENT '账期天数',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-合作中 0-已停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_supplier_no` (`tenant_id`, `supplier_no`),
  KEY `idx_tenant_name` (`tenant_id`, `supplier_name`),
  KEY `idx_tenant_status` (`tenant_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='货商档案表';

-- -----------------------------------------------------------------------------
-- 24. inv_stock 门店库存表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_stock`;
CREATE TABLE `inv_stock` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID，关联sys_store.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT '商品ID，冗余便于查询',
  `on_hand_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '现存量（实物库存）',
  `available_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '可售库存（现存量-锁定量）',
  `locked_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '锁定库存（挂单/待支付/调拨在途）',
  `avg_cost` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '移动加权平均成本',
  `last_in_at` DATETIME DEFAULT NULL COMMENT '最后入库时间',
  `last_out_at` DATETIME DEFAULT NULL COMMENT '最后出库时间',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_store_sku` (`tenant_id`, `store_id`, `sku_id`),
  KEY `idx_tenant_product` (`tenant_id`, `product_id`),
  KEY `idx_tenant_store_available` (`tenant_id`, `store_id`, `available_qty`),
  CONSTRAINT `fk_stock_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_stock_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店库存表';

-- -----------------------------------------------------------------------------
-- 25. inv_stock_ledger 库存流水表（进销存明细）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_stock_ledger`;
CREATE TABLE `inv_stock_ledger` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID，关联sys_store.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID（逻辑外键）',
  `biz_type` TINYINT NOT NULL COMMENT '业务类型：1-采购入库 2-销售出库 3-调拨入库 4-调拨出库 5-盘点盈亏 6-退货入库 7-报损 8-库存调整',
  `biz_no` VARCHAR(32) NOT NULL COMMENT '关联业务单号',
  `change_qty` DECIMAL(14,3) NOT NULL COMMENT '变动数量（正数入库，负数出库）',
  `before_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '变动前库存',
  `after_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '变动后库存',
  `cost_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '本次成本单价',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '本次变动金额',
  `operator_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '操作人ID',
  `occurred_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发生时间',
  `remark` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_tenant_store_sku_time` (`tenant_id`, `store_id`, `sku_id`, `occurred_at`),
  KEY `idx_tenant_biz_no` (`tenant_id`, `biz_no`),
  KEY `idx_tenant_time` (`tenant_id`, `occurred_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='库存流水表';

-- -----------------------------------------------------------------------------
-- 26. inv_transfer 调拨单主表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_transfer`;
CREATE TABLE `inv_transfer` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `transfer_no` VARCHAR(32) NOT NULL COMMENT '调拨单号，租户内唯一',
  `transfer_type` TINYINT NOT NULL DEFAULT 1 COMMENT '调拨类型：1-总部下发 2-门店平级 3-门店退仓',
  `from_store_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '调出门店ID，0-总部仓',
  `to_store_id` BIGINT UNSIGNED NOT NULL COMMENT '调入门店ID，关联sys_store.id',
  `status` TINYINT NOT NULL DEFAULT 0 COMMENT '状态：0-草稿 1-待审核 2-待发货 3-在途 4-已收货 5-已取消',
  `apply_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '申请人ID',
  `apply_at` DATETIME DEFAULT NULL COMMENT '申请时间',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `shipped_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '发货人ID',
  `shipped_at` DATETIME DEFAULT NULL COMMENT '发货时间',
  `received_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '收货人ID',
  `received_at` DATETIME DEFAULT NULL COMMENT '收货时间',
  `has_diff` TINYINT NOT NULL DEFAULT 0 COMMENT '是否存在收货差异：1-是 0-否',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_transfer_no` (`tenant_id`, `transfer_no`),
  KEY `idx_tenant_from_status` (`tenant_id`, `from_store_id`, `status`),
  KEY `idx_tenant_to_status` (`tenant_id`, `to_store_id`, `status`),
  KEY `idx_tenant_created` (`tenant_id`, `created_at`),
  CONSTRAINT `fk_transfer_to_store` FOREIGN KEY (`to_store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='调拨单主表';

-- -----------------------------------------------------------------------------
-- 27. inv_transfer_item 调拨单明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_transfer_item`;
CREATE TABLE `inv_transfer_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `transfer_id` BIGINT UNSIGNED NOT NULL COMMENT '调拨单ID，关联inv_transfer.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `apply_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '申请调拨数量',
  `shipped_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '实际发货数量',
  `received_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '实际收货数量',
  `diff_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '差异数量（收货-发货）',
  `cost_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '调拨成本单价',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '调拨金额',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_transfer_sku` (`tenant_id`, `transfer_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_ti_transfer` FOREIGN KEY (`transfer_id`) REFERENCES `inv_transfer` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_ti_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='调拨单明细表';

-- -----------------------------------------------------------------------------
-- 28. inv_requisition 要货申请表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_requisition`;
CREATE TABLE `inv_requisition` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `req_no` VARCHAR(32) NOT NULL COMMENT '要货申请单号，租户内唯一',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '申请门店ID，关联sys_store.id',
  `target_type` TINYINT NOT NULL DEFAULT 1 COMMENT '要货对象：1-总部 2-指定门店',
  `target_store_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '目标门店ID，0-总部',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待审核 2-已审核 3-配货中 4-已完成 5-已驳回 6-已取消',
  `apply_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '申请人ID',
  `apply_at` DATETIME DEFAULT NULL COMMENT '申请时间',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `audit_remark` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '审核意见',
  `expected_date` DATE DEFAULT NULL COMMENT '期望到货日期',
  `transfer_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '关联生成的调拨单ID（逻辑外键）',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_req_no` (`tenant_id`, `req_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `status`),
  KEY `idx_tenant_apply_at` (`tenant_id`, `apply_at`),
  CONSTRAINT `fk_req_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='要货申请表';

-- -----------------------------------------------------------------------------
-- 29. inv_requisition_item 要货申请明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_requisition_item`;
CREATE TABLE `inv_requisition_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `requisition_id` BIGINT UNSIGNED NOT NULL COMMENT '要货申请ID，关联inv_requisition.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `req_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '申请数量',
  `approved_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '审核通过数量',
  `fulfilled_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '已配货数量',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_req_sku` (`tenant_id`, `requisition_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_ri_req` FOREIGN KEY (`requisition_id`) REFERENCES `inv_requisition` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_ri_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='要货申请明细表';

-- -----------------------------------------------------------------------------
-- 30. inv_purchase_order 采购订货单主表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_purchase_order`;
CREATE TABLE `inv_purchase_order` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `po_no` VARCHAR(32) NOT NULL COMMENT '采购订单号，租户内唯一',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '收货门店ID，关联sys_store.id',
  `supplier_id` BIGINT UNSIGNED NOT NULL COMMENT '货商ID，关联sup_supplier.id',
  `order_type` TINYINT NOT NULL DEFAULT 1 COMMENT '采购类型：1-正常采购 2-补货申请 3-采购退货',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待审核 2-已审核 3-部分入库 4-已入库 5-已取消',
  `total_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '采购总数量',
  `total_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '采购总金额',
  `tax_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '税额',
  `expected_at` DATE DEFAULT NULL COMMENT '预计到货日期',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_po_no` (`tenant_id`, `po_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `status`),
  KEY `idx_tenant_supplier` (`tenant_id`, `supplier_id`),
  CONSTRAINT `fk_po_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_po_supplier` FOREIGN KEY (`supplier_id`) REFERENCES `sup_supplier` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='采购订货单主表';

-- -----------------------------------------------------------------------------
-- 31. inv_purchase_order_item 采购订货单明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_purchase_order_item`;
CREATE TABLE `inv_purchase_order_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `po_id` BIGINT UNSIGNED NOT NULL COMMENT '采购订单ID，关联inv_purchase_order.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '采购数量',
  `received_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '已入库数量',
  `purchase_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '采购单价',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '采购金额',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_po_sku` (`tenant_id`, `po_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_poi_po` FOREIGN KEY (`po_id`) REFERENCES `inv_purchase_order` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_poi_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='采购订货单明细表';

-- -----------------------------------------------------------------------------
-- 32. inv_stocktake 盘点单主表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_stocktake`;
CREATE TABLE `inv_stocktake` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `stocktake_no` VARCHAR(32) NOT NULL COMMENT '盘点单号，租户内唯一',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '盘点门店ID，关联sys_store.id',
  `stocktake_type` TINYINT NOT NULL DEFAULT 1 COMMENT '盘点类型：1-全盘 2-抽盘 3-快速盘点',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-草稿 2-盘点中 3-待审核 4-已审核 5-已调整',
  `plan_date` DATE DEFAULT NULL COMMENT '计划盘点日期',
  `start_at` DATETIME DEFAULT NULL COMMENT '开始时间',
  `end_at` DATETIME DEFAULT NULL COMMENT '结束时间',
  `profit_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '盘盈数量合计',
  `loss_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '盘亏数量合计',
  `profit_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '盘盈金额合计',
  `loss_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '盘亏金额合计',
  `operator_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '盘点人ID',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_stocktake_no` (`tenant_id`, `stocktake_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `status`),
  KEY `idx_tenant_plan_date` (`tenant_id`, `plan_date`),
  CONSTRAINT `fk_st_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='盘点单主表';

-- -----------------------------------------------------------------------------
-- 33. inv_stocktake_item 盘点单明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `inv_stocktake_item`;
CREATE TABLE `inv_stocktake_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `stocktake_id` BIGINT UNSIGNED NOT NULL COMMENT '盘点单ID，关联inv_stocktake.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `book_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '账面库存数量',
  `actual_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '实盘数量',
  `diff_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '差异数量（实盘-账面）',
  `cost_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '成本单价',
  `diff_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '差异金额',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_stocktake_sku` (`tenant_id`, `stocktake_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_sti_st` FOREIGN KEY (`stocktake_id`) REFERENCES `inv_stocktake` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_sti_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='盘点单明细表';

-- =============================================================================
-- 四、收银、订单、支付、交班
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 34. om_order 销售订单主表（收银单）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `om_order`;
CREATE TABLE `om_order` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（订单ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `order_no` VARCHAR(40) NOT NULL COMMENT '订单号，租户内唯一',
  `client_order_no` VARCHAR(64) DEFAULT NULL COMMENT '客户端订单号，用于离线补传幂等（可为空，空值不参与唯一校验）',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '发生门店ID，关联sys_store.id',
  `shift_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '交班记录ID，关联om_shift.id（逻辑外键）',
  `cashier_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '收银员ID，关联sys_user.id（逻辑外键）',
  `member_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '会员ID，0表示非会员（逻辑外键）',
  `order_type` TINYINT NOT NULL DEFAULT 1 COMMENT '订单类型：1-零售 2-退货 3-换货（批发订单独立存 biz_wholesale_order）',
  `source` TINYINT NOT NULL DEFAULT 1 COMMENT '订单来源：1-POS 2-小程序 3-O2O外卖 4-自助机 5-团购核销',
  `order_status` TINYINT NOT NULL DEFAULT 1 COMMENT '订单状态：1-待支付 2-已完成 3-已退款 4-部分退款 5-已取消 6-挂单',
  `pay_status` TINYINT NOT NULL DEFAULT 0 COMMENT '支付状态：0-未支付 1-部分支付 2-已支付 3-已退款',
  `biz_date` DATE NOT NULL COMMENT '业务日期（按门店营业日）',
  `total_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '商品总数量',
  `total_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '商品原价合计',
  `discount_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '优惠合计',
  `promo_discount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '促销优惠金额',
  `member_discount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '会员优惠金额',
  `coupon_discount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '折扣码/券优惠金额',
  `payable_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '应收金额',
  `paid_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '实收金额',
  `change_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '找零金额',
  `cost_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '成本金额',
  `gross_profit` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '毛利额',
  `currency` VARCHAR(8) NOT NULL DEFAULT 'CNY' COMMENT '付款币种',
  `offline_flag` TINYINT NOT NULL DEFAULT 0 COMMENT '是否离线补传：1-是 0-否',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID（收银员）',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间（下单时间）',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_order_no` (`tenant_id`, `order_no`),
  UNIQUE KEY `uk_tenant_client_order_no` (`tenant_id`, `client_order_no`),
  KEY `idx_tenant_store_bizdate` (`tenant_id`, `store_id`, `biz_date`),
  KEY `idx_tenant_member` (`tenant_id`, `member_id`, `created_at`),
  KEY `idx_tenant_shift` (`tenant_id`, `shift_id`),
  KEY `idx_tenant_cashier` (`tenant_id`, `cashier_id`, `biz_date`),
  CONSTRAINT `fk_order_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='销售订单主表';

-- -----------------------------------------------------------------------------
-- 35. om_order_item 销售订单明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `om_order_item`;
CREATE TABLE `om_order_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `order_id` BIGINT UNSIGNED NOT NULL COMMENT '订单ID，关联om_order.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID（冗余，便于报表）',
  `product_id` BIGINT UNSIGNED NOT NULL COMMENT '商品ID（逻辑外键）',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID（逻辑外键）',
  `product_name` VARCHAR(200) NOT NULL COMMENT '商品名称快照',
  `barcode` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '条码快照',
  `unit_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '成交单价',
  `qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '数量',
  `discount_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '行优惠金额',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '行成交金额',
  `promotion_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '命中促销ID，0表示无',
  `cost_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '成本单价快照',
  `gross_profit` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '行毛利额',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_tenant_order` (`tenant_id`, `order_id`),
  KEY `idx_tenant_sku_time` (`tenant_id`, `sku_id`, `created_at`),
  KEY `idx_tenant_product` (`tenant_id`, `product_id`),
  CONSTRAINT `fk_oi_order` FOREIGN KEY (`order_id`) REFERENCES `om_order` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='销售订单明细表';

-- -----------------------------------------------------------------------------
-- 36. om_payment 支付流水表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `om_payment`;
CREATE TABLE `om_payment` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `pay_no` VARCHAR(40) NOT NULL COMMENT '支付流水号，租户内唯一',
  `order_id` BIGINT UNSIGNED NOT NULL COMMENT '订单ID，关联om_order.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID',
  `pay_method` TINYINT NOT NULL COMMENT '支付方式：1-现金 2-微信 3-支付宝 4-银行卡 5-储值卡 6-积分 7-团购券 8-数字人民币 9-O2O平台结算',
  `pay_channel` VARCHAR(32) NOT NULL DEFAULT '' COMMENT '支付渠道编码',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '支付金额',
  `currency` VARCHAR(8) NOT NULL DEFAULT 'CNY' COMMENT '币种',
  `trade_no` VARCHAR(64) DEFAULT NULL COMMENT '第三方交易号（现金等无第三方流水时为空，空值不参与唯一校验）',
  `pay_status` TINYINT NOT NULL DEFAULT 1 COMMENT '支付状态：1-待支付 2-成功 3-失败 4-已退款',
  `refunded_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '已退款金额',
  `paid_at` DATETIME DEFAULT NULL COMMENT '支付成功时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_pay_no` (`tenant_id`, `pay_no`),
  UNIQUE KEY `uk_tenant_trade_no` (`tenant_id`, `trade_no`),
  KEY `idx_tenant_order` (`tenant_id`, `order_id`),
  KEY `idx_tenant_store_time` (`tenant_id`, `store_id`, `created_at`),
  CONSTRAINT `fk_pay_order` FOREIGN KEY (`order_id`) REFERENCES `om_order` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='支付流水表';

-- -----------------------------------------------------------------------------
-- 37. om_refund 退款单表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `om_refund`;
CREATE TABLE `om_refund` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `refund_no` VARCHAR(40) NOT NULL COMMENT '退款单号，租户内唯一',
  `order_id` BIGINT UNSIGNED NOT NULL COMMENT '原订单ID，关联om_order.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '退款门店ID',
  `shift_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '退款所属交班ID',
  `cashier_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '操作收银员ID',
  `refund_type` TINYINT NOT NULL DEFAULT 1 COMMENT '退款类型：1-整单退款 2-部分退款',
  `refund_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '退款金额',
  `refund_reason` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '退款原因',
  `refund_method` TINYINT NOT NULL DEFAULT 1 COMMENT '退款方式：1-原路退回 2-现金 3-储值卡',
  `refund_status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待审核 2-退款中 3-已退款 4-已驳回 5-退款失败',
  `apply_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '申请人ID',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `refunded_at` DATETIME DEFAULT NULL COMMENT '退款完成时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_refund_no` (`tenant_id`, `refund_no`),
  KEY `idx_tenant_order` (`tenant_id`, `order_id`),
  KEY `idx_tenant_store_time` (`tenant_id`, `store_id`, `created_at`),
  CONSTRAINT `fk_refund_order` FOREIGN KEY (`order_id`) REFERENCES `om_order` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='退款单表';

-- -----------------------------------------------------------------------------
-- 38. om_shift 交班记录表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `om_shift`;
CREATE TABLE `om_shift` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `shift_no` VARCHAR(40) NOT NULL COMMENT '交班单号，租户内唯一',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID，关联sys_store.id',
  `cashier_id` BIGINT UNSIGNED NOT NULL COMMENT '收银员ID，关联sys_user.id',
  `shift_status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-进行中 2-待审核 3-已交班 4-异常待处理',
  `start_at` DATETIME NOT NULL COMMENT '开班时间',
  `end_at` DATETIME DEFAULT NULL COMMENT '交班时间',
  `opening_cash` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '备用金/期初现金',
  `cash_sales` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '现金销售额',
  `non_cash_sales` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '非现金销售额',
  `refund_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '退款金额',
  `recharge_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '会员充值金额',
  `order_count` INT NOT NULL DEFAULT 0 COMMENT '订单笔数',
  `expected_cash` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '应有现金（备用金+现金销售-现金退款）',
  `actual_cash` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '实交现金',
  `diff_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '长短款金额（实交-应有）',
  `handover_user_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '接班人ID',
  `audit_user_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `audit_remark` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '审核意见',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_shift_no` (`tenant_id`, `shift_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `shift_status`),
  KEY `idx_tenant_cashier_start` (`tenant_id`, `cashier_id`, `start_at`),
  CONSTRAINT `fk_shift_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='交班记录表';

-- =============================================================================
-- 五、会员
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 39. mem_level 会员等级表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `mem_level`;
CREATE TABLE `mem_level` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `level_code` VARCHAR(32) NOT NULL COMMENT '等级编码',
  `level_name` VARCHAR(64) NOT NULL COMMENT '等级名称',
  `level_no` INT NOT NULL DEFAULT 1 COMMENT '等级序号，数值越大等级越高',
  `upgrade_points` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '升级所需累计积分',
  `discount_rate` DECIMAL(5,2) NOT NULL DEFAULT 100.00 COMMENT '会员折扣率（100=无折扣）',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_level_code` (`tenant_id`, `level_code`),
  KEY `idx_tenant_level_no` (`tenant_id`, `level_no`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='会员等级表';

-- -----------------------------------------------------------------------------
-- 40. mem_member 会员档案表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `mem_member`;
CREATE TABLE `mem_member` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（会员ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键），会员在全租户内通用',
  `member_no` VARCHAR(32) NOT NULL COMMENT '会员号，租户内唯一',
  `phone` VARCHAR(20) DEFAULT NULL COMMENT '手机号，租户内唯一（用于跨店识别，空值不参与唯一校验）',
  `member_name` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '会员姓名',
  `gender` TINYINT NOT NULL DEFAULT 0 COMMENT '性别：0-未知 1-男 2-女',
  `birthday` DATE DEFAULT NULL COMMENT '生日（用于生日提醒）',
  `level_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '会员等级ID，关联mem_level.id',
  `register_store_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '开卡门店ID（业绩归属）',
  `register_at` DATETIME DEFAULT NULL COMMENT '开卡时间',
  `source` TINYINT NOT NULL DEFAULT 1 COMMENT '来源：1-门店开卡 2-小程序 3-导入',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-正常 2-冻结 3-注销',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_member_no` (`tenant_id`, `member_no`),
  UNIQUE KEY `uk_tenant_phone` (`tenant_id`, `phone`),
  KEY `idx_tenant_level` (`tenant_id`, `level_id`),
  KEY `idx_tenant_register_store` (`tenant_id`, `register_store_id`),
  KEY `idx_tenant_birthday` (`tenant_id`, `birthday`),
  CONSTRAINT `fk_member_level` FOREIGN KEY (`level_id`) REFERENCES `mem_level` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='会员档案表';

-- -----------------------------------------------------------------------------
-- 41. mem_account 会员资产账户表（租户级，跨店通用）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `mem_account`;
CREATE TABLE `mem_account` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `member_id` BIGINT UNSIGNED NOT NULL COMMENT '会员ID，关联mem_member.id',
  `balance` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '本金余额（储值）',
  `gift_balance` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '赠送余额',
  `points` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '积分余额',
  `change_balance` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '零钱余额',
  `total_recharge` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '累计充值金额',
  `total_consume` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '累计消费金额',
  `last_consume_at` DATETIME DEFAULT NULL COMMENT '最后消费时间',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-正常 2-冻结',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号（资产并发扣减）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_member` (`tenant_id`, `member_id`),
  KEY `idx_tenant_points` (`tenant_id`, `points`),
  CONSTRAINT `fk_account_member` FOREIGN KEY (`member_id`) REFERENCES `mem_member` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='会员资产账户表';

-- -----------------------------------------------------------------------------
-- 42. mem_account_ledger 会员资产流水表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `mem_account_ledger`;
CREATE TABLE `mem_account_ledger` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `member_id` BIGINT UNSIGNED NOT NULL COMMENT '会员ID，关联mem_member.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '实际发生门店ID（业绩归属依据）',
  `account_type` TINYINT NOT NULL COMMENT '资产类型：1-本金余额 2-赠送余额 3-积分 4-零钱',
  `biz_type` TINYINT NOT NULL COMMENT '业务类型：1-充值 2-消费 3-退款 4-积分兑换 5-积分抵扣 6-调整 7-过期',
  `biz_no` VARCHAR(40) NOT NULL DEFAULT '' COMMENT '关联业务单号',
  `change_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '变动金额/积分（正增负减）',
  `before_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '变动前余额',
  `after_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '变动后余额',
  `operator_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '操作人ID',
  `occurred_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发生时间',
  `remark` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_tenant_member_time` (`tenant_id`, `member_id`, `occurred_at`),
  KEY `idx_tenant_store_time` (`tenant_id`, `store_id`, `occurred_at`),
  KEY `idx_tenant_biz_no` (`tenant_id`, `biz_no`),
  CONSTRAINT `fk_ledger_member` FOREIGN KEY (`member_id`) REFERENCES `mem_member` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='会员资产流水表';

-- -----------------------------------------------------------------------------
-- 43. mem_recharge 会员充值单表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `mem_recharge`;
CREATE TABLE `mem_recharge` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `recharge_no` VARCHAR(40) NOT NULL COMMENT '充值单号，租户内唯一',
  `member_id` BIGINT UNSIGNED NOT NULL COMMENT '会员ID，关联mem_member.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '充值门店ID（业绩归属）',
  `shift_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '交班记录ID',
  `cashier_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '收银员ID',
  `pay_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '实收金额',
  `gift_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '赠送金额',
  `total_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '到账总额（实收+赠送）',
  `pay_method` TINYINT NOT NULL DEFAULT 1 COMMENT '支付方式：1-现金 2-微信 3-支付宝 4-银行卡',
  `pay_status` TINYINT NOT NULL DEFAULT 1 COMMENT '支付状态：0-未支付 1-已支付 2-已退款',
  `recharge_at` DATETIME DEFAULT NULL COMMENT '充值时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_recharge_no` (`tenant_id`, `recharge_no`),
  KEY `idx_tenant_member` (`tenant_id`, `member_id`, `recharge_at`),
  KEY `idx_tenant_store_time` (`tenant_id`, `store_id`, `recharge_at`),
  CONSTRAINT `fk_recharge_member` FOREIGN KEY (`member_id`) REFERENCES `mem_member` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='会员充值单表';

-- =============================================================================
-- 六、财务
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 44. fin_account 现金银行账户表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `fin_account`;
CREATE TABLE `fin_account` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `store_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '所属门店ID，0-总部账户',
  `account_no` VARCHAR(32) NOT NULL COMMENT '账户编码，租户内唯一',
  `account_name` VARCHAR(100) NOT NULL COMMENT '账户名称',
  `account_type` TINYINT NOT NULL DEFAULT 1 COMMENT '账户类型：1-现金 2-银行 3-第三方支付',
  `bank_name` VARCHAR(100) NOT NULL DEFAULT '' COMMENT '开户行',
  `bank_account` VARCHAR(64) NOT NULL DEFAULT '' COMMENT '银行账号（加密存储）',
  `init_balance` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '期初余额',
  `current_balance` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '当前余额',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_store_account_no` (`tenant_id`, `store_id`, `account_no`),
  KEY `idx_tenant_store` (`tenant_id`, `store_id`),
  KEY `idx_tenant_type` (`tenant_id`, `account_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='现金银行账户表';

-- -----------------------------------------------------------------------------
-- 45. fin_store_deposit 门店交款单表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `fin_store_deposit`;
CREATE TABLE `fin_store_deposit` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `deposit_no` VARCHAR(40) NOT NULL COMMENT '交款单号，租户内唯一',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '交款门店ID，关联sys_store.id',
  `shift_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '关联交班ID，关联om_shift.id',
  `account_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '收款账户ID，关联fin_account.id（未指定时为空）',
  `deposit_type` TINYINT NOT NULL DEFAULT 1 COMMENT '交款方式：1-现金交款 2-银行转账 3-第三方转账',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '交款金额',
  `deposit_status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待审核 2-已确认 3-已驳回',
  `deposit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '交款人ID',
  `deposit_at` DATETIME DEFAULT NULL COMMENT '交款时间',
  `confirm_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '财务确认人ID',
  `confirm_at` DATETIME DEFAULT NULL COMMENT '财务确认时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_deposit_no` (`tenant_id`, `deposit_no`),
  KEY `idx_tenant_store_status` (`tenant_id`, `store_id`, `deposit_status`),
  KEY `idx_tenant_shift` (`tenant_id`, `shift_id`),
  CONSTRAINT `fk_deposit_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_deposit_account` FOREIGN KEY (`account_id`) REFERENCES `fin_account` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店交款单表';

-- =============================================================================
-- 七、批发管理（本期实现）
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 46. biz_customer 批发客户档案表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `biz_customer`;
CREATE TABLE `biz_customer` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID（客户ID）',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `customer_no` VARCHAR(32) NOT NULL COMMENT '客户编码，租户内唯一',
  `customer_name` VARCHAR(100) NOT NULL COMMENT '客户名称',
  `customer_type` TINYINT NOT NULL DEFAULT 1 COMMENT '客户类型：1-经销商 2-团购客户 3-企业客户',
  `customer_level` TINYINT NOT NULL DEFAULT 1 COMMENT '客户等级：1-普通 2-银牌 3-金牌',
  `contact_name` VARCHAR(50) NOT NULL DEFAULT '' COMMENT '联系人',
  `contact_phone` VARCHAR(20) NOT NULL DEFAULT '' COMMENT '联系电话',
  `address` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '地址',
  `settle_type` TINYINT NOT NULL DEFAULT 1 COMMENT '结算方式：1-现结 2-账期 3-月结',
  `credit_limit` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '信用额度',
  `credit_days` INT NOT NULL DEFAULT 0 COMMENT '账期天数',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-合作中 0-已停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_customer_no` (`tenant_id`, `customer_no`),
  KEY `idx_tenant_name` (`tenant_id`, `customer_name`),
  KEY `idx_tenant_status` (`tenant_id`, `status`, `customer_level`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='批发客户档案表';

-- -----------------------------------------------------------------------------
-- 47. biz_customer_price 批发客户价格体系表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `biz_customer_price`;
CREATE TABLE `biz_customer_price` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `customer_id` BIGINT UNSIGNED NOT NULL COMMENT '客户ID，关联biz_customer.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `wholesale_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '客户批发价',
  `discount_rate` DECIMAL(5,2) NOT NULL DEFAULT 100.00 COMMENT '客户折扣率（100=无折扣）',
  `min_qty` DECIMAL(14,3) NOT NULL DEFAULT 1.000 COMMENT '起订数量',
  `effective_from` DATETIME DEFAULT NULL COMMENT '生效开始时间',
  `effective_to` DATETIME DEFAULT NULL COMMENT '生效结束时间，NULL表示长期',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-生效 0-失效',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_customer_sku` (`tenant_id`, `customer_id`, `sku_id`),
  KEY `idx_tenant_sku` (`tenant_id`, `sku_id`),
  CONSTRAINT `fk_bcp_customer` FOREIGN KEY (`customer_id`) REFERENCES `biz_customer` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_bcp_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='批发客户价格体系表';

-- -----------------------------------------------------------------------------
-- 48. biz_wholesale_order 批发订单主表（订货/销售/退货共用）
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `biz_wholesale_order`;
CREATE TABLE `biz_wholesale_order` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `order_no` VARCHAR(40) NOT NULL COMMENT '批发订单号，租户内唯一',
  `customer_id` BIGINT UNSIGNED NOT NULL COMMENT '客户ID，关联biz_customer.id',
  `store_id` BIGINT UNSIGNED DEFAULT NULL COMMENT '发货门店ID，NULL表示总部仓',
  `order_type` TINYINT NOT NULL DEFAULT 1 COMMENT '单据类型：1-订货 2-销售 3-退货',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待审核 2-已审核 3-部分出库 4-已完成 5-已取消 6-已驳回',
  `biz_date` DATE NOT NULL COMMENT '业务日期',
  `total_qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '商品总数量',
  `total_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '商品原价合计',
  `discount_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '优惠合计',
  `receivable_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '应收金额',
  `paid_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '已收金额',
  `credit_flag` TINYINT NOT NULL DEFAULT 0 COMMENT '是否占用信用额度：1-是 0-否',
  `expected_date` DATE DEFAULT NULL COMMENT '预计发货/到货日期',
  `audit_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '审核人ID',
  `audit_at` DATETIME DEFAULT NULL COMMENT '审核时间',
  `outbound_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '出库人ID',
  `outbound_at` DATETIME DEFAULT NULL COMMENT '出库时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_wholesale_no` (`tenant_id`, `order_no`),
  KEY `idx_tenant_customer_status` (`tenant_id`, `customer_id`, `status`),
  KEY `idx_tenant_store_date` (`tenant_id`, `store_id`, `biz_date`),
  CONSTRAINT `fk_bwo_customer` FOREIGN KEY (`customer_id`) REFERENCES `biz_customer` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_bwo_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='批发订单主表';

-- -----------------------------------------------------------------------------
-- 49. biz_wholesale_order_item 批发订单明细表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `biz_wholesale_order_item`;
CREATE TABLE `biz_wholesale_order_item` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `order_id` BIGINT UNSIGNED NOT NULL COMMENT '批发订单ID，关联biz_wholesale_order.id',
  `sku_id` BIGINT UNSIGNED NOT NULL COMMENT 'SKU ID，关联pms_product_sku.id',
  `qty` DECIMAL(14,3) NOT NULL DEFAULT 0.000 COMMENT '数量（退货为负数）',
  `unit_price` DECIMAL(12,2) NOT NULL DEFAULT 0.00 COMMENT '成交单价',
  `discount_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '行优惠金额',
  `amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '行金额',
  `cost_price` DECIMAL(12,4) NOT NULL DEFAULT 0.0000 COMMENT '成本单价快照',
  `gross_profit` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '行毛利额',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  KEY `idx_tenant_order` (`tenant_id`, `order_id`),
  KEY `idx_tenant_sku_time` (`tenant_id`, `sku_id`, `created_at`),
  CONSTRAINT `fk_bwoi_order` FOREIGN KEY (`order_id`) REFERENCES `biz_wholesale_order` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_bwoi_sku` FOREIGN KEY (`sku_id`) REFERENCES `pms_product_sku` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='批发订单明细表';

-- =============================================================================
-- 八、O2O 外卖（本期实现）
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 50. o2o_platform 外卖平台配置表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `o2o_platform`;
CREATE TABLE `o2o_platform` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `platform_code` VARCHAR(32) NOT NULL COMMENT '平台编码：MEITUAN/ELEME/DOUYIN',
  `platform_name` VARCHAR(64) NOT NULL COMMENT '平台名称',
  `app_key` VARCHAR(128) NOT NULL DEFAULT '' COMMENT '平台AppKey',
  `app_secret_enc` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '平台密钥（加密存储）',
  `callback_url` VARCHAR(255) NOT NULL DEFAULT '' COMMENT '回调地址',
  `commission_rate` DECIMAL(5,2) NOT NULL DEFAULT 0.00 COMMENT '平台抽佣比例（%）',
  `settle_cycle` TINYINT NOT NULL DEFAULT 1 COMMENT '结算周期：1-日结 2-周结 3-月结',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-启用 0-停用',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_platform` (`tenant_id`, `platform_code`),
  KEY `idx_tenant_status` (`tenant_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='外卖平台配置表';

-- -----------------------------------------------------------------------------
-- 51. o2o_store_mapping 门店与平台门店映射表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `o2o_store_mapping`;
CREATE TABLE `o2o_store_mapping` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `platform_id` BIGINT UNSIGNED NOT NULL COMMENT '平台ID，关联o2o_platform.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '本系统门店ID，关联sys_store.id',
  `platform_store_id` VARCHAR(64) NOT NULL COMMENT '平台侧门店ID',
  `platform_store_name` VARCHAR(100) NOT NULL DEFAULT '' COMMENT '平台侧门店名称',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-已绑定 0-已解绑',
  `created_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '创建人ID',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '更新人ID',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` TINYINT NOT NULL DEFAULT 0 COMMENT '逻辑删除：0-未删除 1-已删除',
  `version` INT NOT NULL DEFAULT 0 COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_platform_store` (`tenant_id`, `platform_id`, `store_id`),
  UNIQUE KEY `uk_tenant_platform_out_store` (`tenant_id`, `platform_id`, `platform_store_id`),
  KEY `idx_tenant_store` (`tenant_id`, `store_id`),
  CONSTRAINT `fk_osp_platform` FOREIGN KEY (`platform_id`) REFERENCES `o2o_platform` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_osp_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='门店与平台门店映射表';

-- -----------------------------------------------------------------------------
-- 52. o2o_order 外卖订单映射表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `o2o_order`;
CREATE TABLE `o2o_order` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `platform_id` BIGINT UNSIGNED NOT NULL COMMENT '平台ID，关联o2o_platform.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '发生门店ID，关联sys_store.id',
  `platform_order_no` VARCHAR(64) NOT NULL COMMENT '平台订单号',
  `om_order_id` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '本系统订单ID，关联om_order.id（逻辑外键）',
  `platform_status` VARCHAR(32) NOT NULL DEFAULT '' COMMENT '平台原始状态',
  `internal_status` TINYINT NOT NULL DEFAULT 1 COMMENT '内部状态：1-待接单 2-已接单 3-配送中 4-已完成 5-已取消 6-退款',
  `total_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '商品金额',
  `delivery_fee` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '配送费',
  `platform_subsidy` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '平台补贴',
  `commission_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '平台抽佣',
  `settle_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '预计结算金额',
  `reconcile_status` TINYINT NOT NULL DEFAULT 0 COMMENT '对账状态：0-未对账 1-已对账 2-有差异',
  `accepted_at` DATETIME DEFAULT NULL COMMENT '接单时间',
  `completed_at` DATETIME DEFAULT NULL COMMENT '完成时间',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_platform_order` (`tenant_id`, `platform_id`, `platform_order_no`),
  KEY `idx_tenant_om_order` (`tenant_id`, `om_order_id`),
  KEY `idx_tenant_store_time` (`tenant_id`, `store_id`, `created_at`),
  KEY `idx_tenant_reconcile` (`tenant_id`, `reconcile_status`, `created_at`),
  CONSTRAINT `fk_oo_platform` FOREIGN KEY (`platform_id`) REFERENCES `o2o_platform` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_oo_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='外卖订单映射表';

-- -----------------------------------------------------------------------------
-- 53. o2o_reconciliation O2O/团购对账表
-- -----------------------------------------------------------------------------
DROP TABLE IF EXISTS `o2o_reconciliation`;
CREATE TABLE `o2o_reconciliation` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `tenant_id` BIGINT UNSIGNED NOT NULL COMMENT '租户ID（多租户隔离键）',
  `platform_id` BIGINT UNSIGNED NOT NULL COMMENT '平台ID，关联o2o_platform.id',
  `store_id` BIGINT UNSIGNED NOT NULL COMMENT '门店ID，关联sys_store.id',
  `bill_date` DATE NOT NULL COMMENT '账单日期',
  `order_count` INT NOT NULL DEFAULT 0 COMMENT '账单订单数',
  `platform_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '平台账单金额',
  `system_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '系统订单金额',
  `commission_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '平台抽佣金额',
  `diff_amount` DECIMAL(14,2) NOT NULL DEFAULT 0.00 COMMENT '差异金额（平台-系统）',
  `status` TINYINT NOT NULL DEFAULT 1 COMMENT '状态：1-待对账 2-已对账 3-差异处理中 4-已完成',
  `reconcile_by` BIGINT UNSIGNED NOT NULL DEFAULT 0 COMMENT '对账人ID',
  `reconcile_at` DATETIME DEFAULT NULL COMMENT '对账时间',
  `remark` VARCHAR(500) NOT NULL DEFAULT '' COMMENT '备注',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_platform_store_date` (`tenant_id`, `platform_id`, `store_id`, `bill_date`),
  KEY `idx_tenant_date_status` (`tenant_id`, `bill_date`, `status`),
  CONSTRAINT `fk_orec_platform` FOREIGN KEY (`platform_id`) REFERENCES `o2o_platform` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_orec_store` FOREIGN KEY (`store_id`) REFERENCES `sys_store` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci COMMENT='O2O/团购对账表';

SET FOREIGN_KEY_CHECKS = 1;

-- =============================================================================
-- 附：核心表关系速查（均在租户 Schema 内；平台库见 sys_tenant/sys_permission）
-- sys_tenant 1─N sys_store / sys_user / sys_role（跨 Schema，逻辑外键）
-- sys_store  1─N sys_user / pms_product_store / inv_stock / om_order / om_shift
-- pms_product 1─N pms_product_sku 1─N pms_store_price / inv_stock
-- pms_promotion 1─N pms_promotion_store / pms_promotion_sku（biz_type 区分零售/批发）
-- inv_requisition 1─1 inv_transfer（审核后生成）
-- inv_transfer 1─N inv_transfer_item
-- om_order 1─N om_order_item / om_payment；1─N om_refund
-- om_shift 1─N om_order（shift_id）；1─1 fin_store_deposit
-- mem_member 1─1 mem_account；1─N mem_account_ledger / mem_recharge
-- biz_customer 1─N biz_customer_price / biz_wholesale_order
-- biz_wholesale_order 1─N biz_wholesale_order_item
-- o2o_platform 1─N o2o_store_mapping / o2o_order / o2o_reconciliation
-- o2o_order N─1 om_order（om_order_id）
-- =============================================================================
