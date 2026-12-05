-- ============================================================
-- S2 数据层初始化（论文第3章 数据库设计）
-- 环境: MySQL 5.7 / utf8mb4
-- 执行: mysql --default-character-set=utf8mb4 -uroot -p < setup.sql
-- 说明: 教学环境示例口令, 上线前必须更换
-- ============================================================

-- 1) 双库: 应用库(会话/消息) + 数仓库(四平台星型8表)
CREATE DATABASE IF NOT EXISTS `ecommerce_sales` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
CREATE DATABASE IF NOT EXISTS `multi_platform_dw` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;

-- 2) 只读分析账号（安全三道防线之一：智能体物理只读）
--    旧口令 GRANT ... IDENTIFIED BY 在5.7下自动建号/改密
GRANT SELECT ON `multi_platform_dw`.* TO 'analysis_ro'@'localhost' IDENTIFIED BY '123456';
GRANT SELECT ON `multi_platform_dw`.* TO 'analysis_ro'@'%' IDENTIFIED BY '123456';
FLUSH PRIVILEGES;

-- 3) 应用库两张表（会话/消息）——放应用库 ecommerce_sales，与数仓库隔离，
--    分析只读账号 analysis_ro 仅授权 multi_platform_dw.*，物理上读不到聊天记录
USE `ecommerce_sales`;

DROP TABLE IF EXISTS `ai_analysis_message`;
DROP TABLE IF EXISTS `ai_analysis_session`;

CREATE TABLE `ai_analysis_session` (
    `session_id` varchar(36) NOT NULL COMMENT '会话ID（UUID）',
    `user_id` bigint NOT NULL DEFAULT 0 COMMENT '所属用户ID（若依 sys_user.user_id）',
    `title` varchar(100) NOT NULL DEFAULT '新会话' COMMENT '会话标题（取首条提问截断）',
    `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '最近活跃时间',
    PRIMARY KEY (`session_id`) USING BTREE,
    KEY `idx_session_user` (`user_id`, `updated_at`) USING BTREE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '智能数据分析-会话表';

CREATE TABLE `ai_analysis_message` (
    `message_id` bigint NOT NULL AUTO_INCREMENT COMMENT '消息ID',
    `session_id` varchar(36) NOT NULL COMMENT '所属会话ID',
    `role` varchar(10) NOT NULL COMMENT '角色：user / assistant',
    `content` mediumtext NOT NULL COMMENT '消息内容（Markdown）',
    `chart_spec` json NULL COMMENT '图表规格数组（仅 assistant 消息可能存在）',
    `sql_text` TEXT NULL COMMENT '本次执行的 SQL（仅 assistant 消息）',
    `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`message_id`) USING BTREE,
    KEY `idx_message_session` (`session_id`) USING BTREE,
    CONSTRAINT `fk_message_session` FOREIGN KEY (`session_id`)
        REFERENCES `ai_analysis_session` (`session_id`) ON DELETE CASCADE
) ENGINE = InnoDB CHARACTER SET = utf8mb4 COLLATE = utf8mb4_general_ci COMMENT = '智能数据分析-消息表';
