-- =====================================================================
-- 01_schema.sql  ·  核心表结构（唯一事实来源）
-- 项目：图书管理系统数据库大作业
-- 依据：specs/13-database-design.md v1、specs/05-domain-model.md、T04
-- 目标：MySQL 8.0.35 / InnoDB / utf8mb4_0900_ai_ci
-- 执行：mysql -u root -p --default-character-set=utf8mb4 library_ms < db/mysql/01_schema.sql
--
-- 【可重复执行】脚本以 DROP TABLE IF EXISTS 开头，仅用于开发库/测试库；
--   生产或已有数据的环境禁止直接执行（T08 初始化脚本会先校验库名）。
--
-- 【相对 SQLite 原始设计的 MySQL 适配（T04 两项决策 + T07 方言）】
--   1) 部分唯一索引不存在于 MySQL 8.0，改用 STORED 生成列 + 唯一索引：
--        loans.active_item_id        仅 ACTIVE 借阅参与唯一
--        borrow_cards.active_reader_id 仅「未删除且未注销」的证参与唯一
--        reservations.active_key     仅 WAITING/READY 参与唯一
--   2) 逻辑删除与业务唯一键冲突：reader_no / card_no / barcode / staff_no
--      改为 alive_* 生成列唯一，删除后可复用学号、条码、工号。
--   3) 日期一律 DATE / DATETIME（不再是 TEXT）；金额一律「分」INT（BR-017）。
--   4) 物理外键统一 ON DELETE RESTRICT / ON UPDATE RESTRICT（逻辑删除，不级联）。
--   5) loans.operator_id 为多态逻辑引用（LIBRARIAN / SYSTEM_ADMIN），不建物理外键。
-- =====================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------
-- 0. 清理（反外键依赖顺序）
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS `daily_stats`;
DROP TABLE IF EXISTS `import_logs`;
DROP TABLE IF EXISTS `operation_logs`;
DROP TABLE IF EXISTS `fine_records`;
DROP TABLE IF EXISTS `reservations`;
DROP TABLE IF EXISTS `loans`;
DROP TABLE IF EXISTS `library_items`;
DROP TABLE IF EXISTS `borrow_cards`;
DROP TABLE IF EXISTS `book_titles`;
DROP TABLE IF EXISTS `borrow_policies`;
DROP TABLE IF EXISTS `fine_rules`;
DROP TABLE IF EXISTS `librarians`;
DROP TABLE IF EXISTS `system_admins`;
DROP TABLE IF EXISTS `readers`;

-- ---------------------------------------------------------------------
-- 1. readers 读者（单表继承 Reader / StudentReader / TeacherReader）
-- ---------------------------------------------------------------------
CREATE TABLE `readers` (
  `id`              INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '读者主键',
  `reader_no`       VARCHAR(32)  NOT NULL                COMMENT '学号/工号，业务唯一键；逻辑删除后可复用',
  `name`            VARCHAR(64)  NOT NULL                COMMENT '姓名',
  `reader_category` VARCHAR(16)  NOT NULL                COMMENT '读者分类（继承判别列）：JUNIOR_COLLEGE/UNDERGRADUATE/POSTGRADUATE/DOCTORAL/TEACHER',
  `contact`         VARCHAR(64)  NULL                    COMMENT '联系方式',
  `grade`           VARCHAR(16)  NULL                    COMMENT '年级（仅学生读者）',
  `department`      VARCHAR(64)  NULL                    COMMENT '院系/单位（仅教师读者）',
  `registered_at`   DATE         NOT NULL                COMMENT '注册日期',
  `password_hash`   VARCHAR(255) NULL     DEFAULT NULL   COMMENT 'bcrypt 口令哈希；NULL 表示不可登录',
  `deleted`         TINYINT UNSIGNED NOT NULL DEFAULT 0  COMMENT '逻辑删除：0=有效 1=已删除（BR-014）',
  `version`         INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  `alive_reader_no` VARCHAR(32) GENERATED ALWAYS AS (
                      CASE WHEN `deleted` = 0 THEN `reader_no` ELSE NULL END
                    ) STORED COMMENT '仅未删除时唯一（替代部分唯一索引）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_readers_alive_reader_no` (`alive_reader_no`),
  KEY `idx_readers_reader_no` (`reader_no`),
  KEY `idx_readers_category` (`reader_category`),
  KEY `idx_readers_deleted` (`deleted`),
  CONSTRAINT `ck_readers_category`
    CHECK (`reader_category` IN ('JUNIOR_COLLEGE','UNDERGRADUATE','POSTGRADUATE','DOCTORAL','TEACHER')),
  CONSTRAINT `ck_readers_grade_department`
    CHECK (`reader_category` = 'TEACHER' OR `department` IS NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='读者（读者分类为继承判别列）';

-- ---------------------------------------------------------------------
-- 2. librarians 图书管理员
-- ---------------------------------------------------------------------
CREATE TABLE `librarians` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '管理员主键',
  `staff_no`      VARCHAR(32)  NOT NULL                COMMENT '工号，业务唯一键；逻辑删除后可复用',
  `name`          VARCHAR(64)  NOT NULL                COMMENT '姓名',
  `role`          VARCHAR(16)  NOT NULL DEFAULT 'LIBRARIAN' COMMENT '角色，固定 LIBRARIAN（BR-016）',
  `password_hash` VARCHAR(255) NULL     DEFAULT NULL   COMMENT 'bcrypt 口令哈希；NULL 表示不可登录',
  `created_at`    DATETIME     NOT NULL                COMMENT '创建时间',
  `deleted`       TINYINT UNSIGNED NOT NULL DEFAULT 0  COMMENT '逻辑删除（Q3：保留历史，不交接）',
  `version`       INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  `alive_staff_no` VARCHAR(32) GENERATED ALWAYS AS (
                      CASE WHEN `deleted` = 0 THEN `staff_no` ELSE NULL END
                    ) STORED COMMENT '仅未删除时唯一',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_librarians_alive_staff_no` (`alive_staff_no`),
  KEY `idx_librarians_staff_no` (`staff_no`),
  CONSTRAINT `ck_librarians_role` CHECK (`role` = 'LIBRARIAN')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='图书管理员（馆员）';

-- ---------------------------------------------------------------------
-- 3. system_admins 系统管理员
-- ---------------------------------------------------------------------
CREATE TABLE `system_admins` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '管理员主键',
  `staff_no`      VARCHAR(32)  NOT NULL                COMMENT '工号，业务唯一键；逻辑删除后可复用',
  `name`          VARCHAR(64)  NOT NULL                COMMENT '姓名',
  `role`          VARCHAR(16)  NOT NULL DEFAULT 'SYSTEM_ADMIN' COMMENT '角色，固定 SYSTEM_ADMIN（BR-016）',
  `password_hash` VARCHAR(255) NULL     DEFAULT NULL   COMMENT 'bcrypt 口令哈希；NULL 表示不可登录',
  `created_at`    DATETIME     NOT NULL                COMMENT '创建时间',
  `deleted`       TINYINT UNSIGNED NOT NULL DEFAULT 0  COMMENT '逻辑删除',
  `version`       INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  `alive_staff_no` VARCHAR(32) GENERATED ALWAYS AS (
                      CASE WHEN `deleted` = 0 THEN `staff_no` ELSE NULL END
                    ) STORED COMMENT '仅未删除时唯一',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_system_admins_alive_staff_no` (`alive_staff_no`),
  KEY `idx_system_admins_staff_no` (`staff_no`),
  CONSTRAINT `ck_system_admins_role` CHECK (`role` = 'SYSTEM_ADMIN')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='系统管理员';

-- ---------------------------------------------------------------------
-- 4. borrow_cards 借阅证（一人至多一张有效证，BR-001）
-- ---------------------------------------------------------------------
CREATE TABLE `borrow_cards` (
  `id`               INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '借阅证主键',
  `card_no`          VARCHAR(32)  NOT NULL                COMMENT '借阅证号，全局唯一（BR-001）；逻辑删除后可复用',
  `reader_id`        INT UNSIGNED NOT NULL                COMMENT '所属读者',
  `status`           VARCHAR(16)  NOT NULL DEFAULT 'ACTIVE' COMMENT 'ACTIVE/LOST/FROZEN/CANCELLED（BR-012）',
  `issued_at`        DATE         NOT NULL                COMMENT '办理日期',
  `updated_at`       DATE         NOT NULL                COMMENT '状态变更日期',
  `deleted`          TINYINT UNSIGNED NOT NULL DEFAULT 0  COMMENT '逻辑删除',
  `version`          INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  `active_reader_id` INT UNSIGNED GENERATED ALWAYS AS (
                       CASE WHEN `deleted` = 0 AND `status` <> 'CANCELLED' THEN `reader_id` ELSE NULL END
                     ) STORED COMMENT '仅有效证参与唯一：一人一证，注销后可重办（UC-002 2a）',
  `alive_card_no`    VARCHAR(32) GENERATED ALWAYS AS (
                       CASE WHEN `deleted` = 0 THEN `card_no` ELSE NULL END
                     ) STORED COMMENT '仅未删除时唯一',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_cards_active_reader` (`active_reader_id`),
  UNIQUE KEY `uq_cards_alive_card_no` (`alive_card_no`),
  KEY `idx_cards_card_no` (`card_no`),
  KEY `idx_cards_reader` (`reader_id`),
  CONSTRAINT `fk_cards_reader` FOREIGN KEY (`reader_id`) REFERENCES `readers` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_cards_status`
    CHECK (`status` IN ('ACTIVE','LOST','FROZEN','CANCELLED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='借阅证';

-- ---------------------------------------------------------------------
-- 5. book_titles 图书标题（书目）
-- ---------------------------------------------------------------------
CREATE TABLE `book_titles` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '标题主键',
  `title`         VARCHAR(255) NOT NULL                COMMENT '书名/题名',
  `authors`       VARCHAR(255) NOT NULL                COMMENT '作者',
  `isbn`          VARCHAR(20)  NULL                    COMMENT 'ISBN（可重复，普通索引）',
  `publisher`     VARCHAR(128) NULL                    COMMENT '出版社（论文类可为空）',
  `category_code` VARCHAR(16)  NULL                    COMMENT '分类/中图分类号',
  `item_type`     VARCHAR(16)  NULL                    COMMENT '载体类型：CHINESE_BOOK/FOREIGN_BOOK/CHINESE_MAGAZINE/FOREIGN_MAGAZINE/THESIS',
  `created_at`    DATETIME     NOT NULL                COMMENT '创建时间',
  `deleted`       TINYINT UNSIGNED NOT NULL DEFAULT 0  COMMENT '逻辑删除（存在副本时由应用拒绝删除，Q4）',
  `version`       INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  KEY `idx_titles_isbn` (`isbn`),
  KEY `idx_titles_title` (`title`),
  KEY `idx_titles_deleted` (`deleted`),
  CONSTRAINT `ck_book_titles_item_type`
    CHECK (`item_type` IS NULL OR `item_type` IN
      ('CHINESE_BOOK','FOREIGN_BOOK','CHINESE_MAGAZINE','FOREIGN_MAGAZINE','THESIS'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='图书标题（书目）';

-- ---------------------------------------------------------------------
-- 6. library_items 馆藏副本（单表继承 Book / Magazine / Thesis）
-- ---------------------------------------------------------------------
CREATE TABLE `library_items` (
  `id`             INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '副本主键',
  `barcode`        VARCHAR(32)  NOT NULL                COMMENT '条码，全局唯一（FR-008）；逻辑删除后可复用',
  `title_id`       INT UNSIGNED NOT NULL                COMMENT '所属标题',
  `item_type`      VARCHAR(16)  NOT NULL                COMMENT '载体类型（继承判别列，与 book_titles.item_type 同枚举）',
  `status`         VARCHAR(16)  NOT NULL DEFAULT 'AVAILABLE' COMMENT 'AVAILABLE/BORROWED/RESERVED/UNAVAILABLE（BR-006）',
  `location`       VARCHAR(64)  NULL                    COMMENT '馆藏位置',
  `language`       VARCHAR(8)   NULL                    COMMENT '语种：CHINESE/FOREIGN（Book/Magazine）',
  `edition`        VARCHAR(32)  NULL                    COMMENT '版次（Book）',
  `issue_no`       VARCHAR(32)  NULL                    COMMENT '期号（Magazine）',
  `advisor`        VARCHAR(64)  NULL                    COMMENT '导师（Thesis）',
  `awarding_unit`  VARCHAR(128) NULL                    COMMENT '授予单位（Thesis）',
  `degree`         VARCHAR(32)  NULL                    COMMENT '学位类型（Thesis）',
  `deleted`        TINYINT UNSIGNED NOT NULL DEFAULT 0  COMMENT '逻辑删除（剔旧，Q5）',
  `version`        INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号（并发借阅，BR-015）',
  `alive_barcode`  VARCHAR(32) GENERATED ALWAYS AS (
                     CASE WHEN `deleted` = 0 THEN `barcode` ELSE NULL END
                   ) STORED COMMENT '仅未删除时唯一',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_items_alive_barcode` (`alive_barcode`),
  KEY `idx_items_barcode` (`barcode`),
  KEY `idx_items_title_status` (`title_id`, `status`),
  KEY `idx_items_status` (`status`),
  CONSTRAINT `fk_items_title` FOREIGN KEY (`title_id`) REFERENCES `book_titles` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_library_items_item_type`
    CHECK (`item_type` IN ('CHINESE_BOOK','FOREIGN_BOOK','CHINESE_MAGAZINE','FOREIGN_MAGAZINE','THESIS')),
  CONSTRAINT `ck_library_items_status`
    CHECK (`status` IN ('AVAILABLE','BORROWED','RESERVED','UNAVAILABLE')),
  CONSTRAINT `ck_library_items_language`
    CHECK (`language` IS NULL OR `language` IN ('CHINESE','FOREIGN'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='馆藏副本（载体类型为继承判别列）';

-- ---------------------------------------------------------------------
-- 7. loans 借阅记录（永久保留，不物理删除，BR-014）
-- ---------------------------------------------------------------------
CREATE TABLE `loans` (
  `id`             INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '借阅记录主键',
  `reader_id`      INT UNSIGNED NOT NULL                COMMENT '借阅读者',
  `item_id`        INT UNSIGNED NOT NULL                COMMENT '借阅副本',
  `borrowed_at`    DATE         NOT NULL                COMMENT '借出日期',
  `due_date`       DATE         NOT NULL                COMMENT '应还日期 = 借出日期 + 借阅期限（自然日）',
  `returned_at`    DATE         NULL                    COMMENT '归还日期，NULL 表示未归还',
  `status`         VARCHAR(16)  NOT NULL DEFAULT 'ACTIVE' COMMENT 'ACTIVE/RETURNED',
  `operator_id`    INT UNSIGNED NOT NULL                COMMENT '经办人主键（多态逻辑引用，按 operator_role 解析）',
  `operator_role`  VARCHAR(16)  NOT NULL DEFAULT 'LIBRARIAN' COMMENT '经办人角色：LIBRARIAN/SYSTEM_ADMIN',
  `created_at`     DATETIME     NOT NULL                COMMENT '记录创建时间',
  `version`        INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  `active_item_id` INT UNSIGNED GENERATED ALWAYS AS (
                     CASE WHEN `status` = 'ACTIVE' THEN `item_id` ELSE NULL END
                   ) STORED COMMENT '同一副本至多一条在借记录（BR-015）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_loans_active_item` (`active_item_id`),
  KEY `idx_loans_reader_status` (`reader_id`, `status`),
  KEY `idx_loans_due_date` (`due_date`),
  KEY `idx_loans_item` (`item_id`),
  CONSTRAINT `fk_loans_reader` FOREIGN KEY (`reader_id`) REFERENCES `readers` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_loans_item` FOREIGN KEY (`item_id`) REFERENCES `library_items` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_loans_status` CHECK (`status` IN ('ACTIVE','RETURNED')),
  CONSTRAINT `ck_loans_operator_role` CHECK (`operator_role` IN ('LIBRARIAN','SYSTEM_ADMIN'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='借阅记录（永久保留）';

-- ---------------------------------------------------------------------
-- 8. reservations 预约记录（针对标题，FIFO）
-- ---------------------------------------------------------------------
CREATE TABLE `reservations` (
  `id`         INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '预约主键',
  `reader_id`  INT UNSIGNED NOT NULL                COMMENT '预约读者',
  `title_id`   INT UNSIGNED NOT NULL                COMMENT '预约标题（预约针对标题，BR-006）',
  `created_at` DATETIME     NOT NULL                COMMENT '创建时间，FIFO 排序依据（BR-009）',
  `status`     VARCHAR(16)  NOT NULL DEFAULT 'WAITING' COMMENT 'WAITING/READY/CANCELLED/FULFILLED',
  `ready_at`   DATETIME     NULL                    COMMENT '到书时间（分配后写入）',
  `expire_at`  DATETIME     NULL                    COMMENT '保留期截止 = ready_at + 3 天（BR-010）',
  `version`    INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  `active_key` VARCHAR(64) GENERATED ALWAYS AS (
                 CASE WHEN `status` IN ('WAITING','READY')
                      THEN CONCAT(`reader_id`, ':', `title_id`) ELSE NULL END
               ) STORED COMMENT '同一读者对同一标题至多一条有效预约（Q6）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_reservations_active` (`active_key`),
  KEY `idx_reservations_queue` (`title_id`, `status`, `created_at`),
  KEY `idx_reservations_reader` (`reader_id`, `status`),
  CONSTRAINT `fk_reservations_reader` FOREIGN KEY (`reader_id`) REFERENCES `readers` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_reservations_title` FOREIGN KEY (`title_id`) REFERENCES `book_titles` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_reservations_status`
    CHECK (`status` IN ('WAITING','READY','CANCELLED','FULFILLED')),
  CONSTRAINT `ck_reservations_expire`
    CHECK (`expire_at` IS NULL OR `ready_at` IS NULL OR `expire_at` >= `ready_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='预约记录';

-- ---------------------------------------------------------------------
-- 9. borrow_policies 借阅规则（每读者分类一条）
-- ---------------------------------------------------------------------
CREATE TABLE `borrow_policies` (
  `id`         INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '规则主键',
  `category`   VARCHAR(16)  NOT NULL                COMMENT '读者分类（BR-002）',
  `max_books`  INT UNSIGNED NOT NULL                COMMENT '借阅册数上限',
  `loan_days`  INT UNSIGNED NOT NULL                COMMENT '借阅期限天数',
  `updated_at` DATETIME     NOT NULL                COMMENT '最后更新时间（Q11：仅对未来借阅生效）',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_policies_category` (`category`),
  CONSTRAINT `ck_policies_category`
    CHECK (`category` IN ('JUNIOR_COLLEGE','UNDERGRADUATE','POSTGRADUATE','DOCTORAL','TEACHER')),
  CONSTRAINT `ck_policies_positive` CHECK (`max_books` > 0 AND `loan_days` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='借阅规则';

-- ---------------------------------------------------------------------
-- 10. fine_rules 罚款规则（每载体类型一条）
-- ---------------------------------------------------------------------
CREATE TABLE `fine_rules` (
  `id`               INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '规则主键',
  `item_type`        VARCHAR(16)  NOT NULL                COMMENT '借出物类型（BR-003）',
  `daily_rate_cents` INT UNSIGNED NOT NULL                COMMENT '日罚金（单位：分）',
  `cap_cents`        INT UNSIGNED NOT NULL DEFAULT 5000   COMMENT '单笔罚款封顶（分），默认 50.00 元（BR-004）',
  `updated_at`       DATETIME     NOT NULL                COMMENT '最后更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_fine_rules_item_type` (`item_type`),
  CONSTRAINT `ck_fine_rules_item_type`
    CHECK (`item_type` IN ('CHINESE_BOOK','FOREIGN_BOOK','CHINESE_MAGAZINE','FOREIGN_MAGAZINE','THESIS')),
  CONSTRAINT `ck_fine_rules_cap` CHECK (`cap_cents` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='罚款规则';

-- ---------------------------------------------------------------------
-- 11. fine_records 罚款记录
-- ---------------------------------------------------------------------
CREATE TABLE `fine_records` (
  `id`               INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '罚款记录主键',
  `loan_id`          INT UNSIGNED NOT NULL                COMMENT '关联借阅记录',
  `reader_id`        INT UNSIGNED NOT NULL                COMMENT '关联读者',
  `item_type`        VARCHAR(16)  NOT NULL                COMMENT '借出物类型（冗余存储，保留计费依据）',
  `overdue_days`     INT UNSIGNED NOT NULL                COMMENT '逾期天数（自然日）',
  `daily_rate_cents` INT UNSIGNED NOT NULL                COMMENT '计费时日单价快照（分）',
  `amount_cents`     INT UNSIGNED NOT NULL                COMMENT '罚款金额（分），已应用封顶（BR-004）',
  `status`           VARCHAR(16)  NOT NULL DEFAULT 'UNPAID' COMMENT 'UNPAID/PAID',
  `created_at`       DATETIME     NULL                    COMMENT '生成时间',
  `paid_at`          DATETIME     NULL                    COMMENT '缴纳时间（PAID 时写入，T18）',
  `version`          INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '乐观锁版本号',
  PRIMARY KEY (`id`),
  KEY `idx_fine_records_reader` (`reader_id`, `status`),
  KEY `idx_fine_records_loan` (`loan_id`),
  CONSTRAINT `fk_fine_records_loan` FOREIGN KEY (`loan_id`) REFERENCES `loans` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `fk_fine_records_reader` FOREIGN KEY (`reader_id`) REFERENCES `readers` (`id`)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT `ck_fine_records_status` CHECK (`status` IN ('UNPAID','PAID')),
  CONSTRAINT `ck_fine_records_paid_at`
    CHECK ((`status` = 'UNPAID' AND `paid_at` IS NULL) OR (`status` = 'PAID'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='罚款记录';

-- ---------------------------------------------------------------------
-- 12. operation_logs 操作审计日志（T24 触发器写入）
-- ---------------------------------------------------------------------
CREATE TABLE `operation_logs` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '日志主键',
  `table_name`    VARCHAR(64)  NOT NULL                COMMENT '被操作的表名',
  `row_id`        INT UNSIGNED NULL                    COMMENT '被操作行的主键',
  `action`        VARCHAR(16)  NOT NULL                COMMENT 'INSERT/UPDATE/DELETE',
  `operator_id`   INT UNSIGNED NULL                    COMMENT '操作人（多态逻辑引用）',
  `operator_role` VARCHAR(16)  NULL                    COMMENT '操作人角色',
  `old_value`     JSON         NULL                    COMMENT '变更前快照',
  `new_value`     JSON         NULL                    COMMENT '变更后快照',
  `remark`        VARCHAR(255) NULL                    COMMENT '备注/触发来源',
  `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间',
  PRIMARY KEY (`id`),
  KEY `idx_logs_table_row` (`table_name`, `row_id`),
  KEY `idx_logs_created_at` (`created_at`),
  CONSTRAINT `ck_logs_action` CHECK (`action` IN ('INSERT','UPDATE','DELETE'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='操作审计日志';

-- ---------------------------------------------------------------------
-- 13. import_logs 数据导入日志（T21 导入校验报告）
-- ---------------------------------------------------------------------
CREATE TABLE `import_logs` (
  `id`            INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '导入批次主键',
  `operator_id`   INT UNSIGNED NULL                    COMMENT '操作人',
  `operator_role` VARCHAR(16)  NULL                    COMMENT '操作人角色',
  `target_table`  VARCHAR(64)  NOT NULL                COMMENT '目标表：readers/library_items/...',
  `file_name`     VARCHAR(255) NULL                    COMMENT '源文件名',
  `total_rows`    INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '总行数',
  `success_rows`  INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '成功行数',
  `failed_rows`   INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '失败行数',
  `error_report`  JSON         NULL                    COMMENT '逐行错误报告（行号+原因）',
  `status`        VARCHAR(16)  NOT NULL DEFAULT 'SUCCESS' COMMENT 'SUCCESS/PARTIAL/FAILED',
  `started_at`    DATETIME     NULL                    COMMENT '开始时间',
  `finished_at`   DATETIME     NULL                    COMMENT '结束时间',
  `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间',
  PRIMARY KEY (`id`),
  KEY `idx_import_logs_target` (`target_table`, `created_at`),
  CONSTRAINT `ck_import_logs_status` CHECK (`status` IN ('SUCCESS','PARTIAL','FAILED'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='数据导入日志';

-- ---------------------------------------------------------------------
-- 14. daily_stats 每日统计快照（T26 事件刷新；仪表盘趋势可直接读）
-- ---------------------------------------------------------------------
CREATE TABLE `daily_stats` (
  `stat_date`     DATE         NOT NULL                COMMENT '统计日期',
  `loans_count`   INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '当日借出数',
  `returns_count` INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '当日归还数',
  `new_readers`   INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '当日新增读者数',
  `overdue_count` INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '当日日终在借逾期数',
  `fines_cents`   INT UNSIGNED NOT NULL DEFAULT 0      COMMENT '当日新增罚款（分）',
  `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '刷新时间',
  PRIMARY KEY (`stat_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
  COMMENT='每日统计快照';

-- ---------------------------------------------------------------------
-- 15. 结构自检
-- ---------------------------------------------------------------------
SELECT TABLE_NAME, TABLE_ROWS, ENGINE, TABLE_COLLATION
  FROM information_schema.TABLES
 WHERE TABLE_SCHEMA = DATABASE()
 ORDER BY TABLE_NAME;

SELECT TABLE_NAME, COLUMN_NAME, EXTRA
  FROM information_schema.COLUMNS
 WHERE TABLE_SCHEMA = DATABASE() AND EXTRA LIKE '%GENERATED%'
 ORDER BY TABLE_NAME;
