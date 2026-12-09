-- =====================================================================
-- 02_views.sql  ·  视图（T22）
-- 依据：specs/13-database-design.md、团队任务文档 T22
-- 说明：
--   1. 全部使用 CREATE OR REPLACE VIEW，可重复执行；
--   2. 目标 MySQL 8.0.35，sql_mode 含 ONLY_FULL_GROUP_BY，GROUP BY 写全；
--   3. 金额一律「分」，展示层再换算为元；
--   4. 申请人在 T22 里给出 7 个视图：可借图书、馆藏总览、在借明细、逾期明细、
--      读者档案、预约队列（ROW_NUMBER）、罚款明细。
-- =====================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------
-- 1. v_available_books 可借图书（按标题聚合可借副本数）
--    对应 BR-008「是否存在可借副本」；检索页与预约准入都读它。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_available_books` AS
SELECT
    t.`id`                            AS `title_id`,
    t.`title`                         AS `title`,
    t.`authors`                       AS `authors`,
    t.`isbn`                          AS `isbn`,
    t.`category_code`                 AS `category_code`,
    t.`item_type`                     AS `item_type`,
    COUNT(i.`id`)                     AS `available_count`,
    MIN(i.`location`)                 AS `first_location`
FROM `book_titles` t
JOIN `library_items` i
  ON i.`title_id` = t.`id`
 AND i.`deleted` = 0
 AND i.`status` = 'AVAILABLE'
WHERE t.`deleted` = 0
GROUP BY t.`id`, t.`title`, t.`authors`, t.`isbn`, t.`category_code`, t.`item_type`;

-- ---------------------------------------------------------------------
-- 2. v_title_inventory 馆藏总览（每个标题的副本总数与各状态数量）
--    仪表盘「馆藏结构」与编目页统计列使用。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_title_inventory` AS
SELECT
    t.`id`                                                    AS `title_id`,
    t.`title`                                                 AS `title`,
    t.`item_type`                                             AS `item_type`,
    COUNT(i.`id`)                                             AS `total_copies`,
    COALESCE(SUM(i.`status` = 'AVAILABLE'), 0)                AS `available_copies`,
    COALESCE(SUM(i.`status` = 'BORROWED'), 0)                 AS `borrowed_copies`,
    COALESCE(SUM(i.`status` = 'RESERVED'), 0)                 AS `reserved_copies`,
    COALESCE(SUM(i.`status` = 'UNAVAILABLE'), 0)              AS `unavailable_copies`
FROM `book_titles` t
LEFT JOIN `library_items` i
  ON i.`title_id` = t.`id`
 AND i.`deleted` = 0
WHERE t.`deleted` = 0
GROUP BY t.`id`, t.`title`, t.`item_type`;

-- ---------------------------------------------------------------------
-- 3. v_active_loans 在借明细（工作台、读者「我的借阅」共用）
--    逾期天数用自然日差，且只对未归还记录有意义。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_active_loans` AS
SELECT
    l.`id`                                    AS `loan_id`,
    l.`reader_id`                             AS `reader_id`,
    r.`reader_no`                             AS `reader_no`,
    r.`name`                                  AS `reader_name`,
    r.`reader_category`                       AS `reader_category`,
    l.`item_id`                               AS `item_id`,
    i.`barcode`                               AS `barcode`,
    t.`id`                                    AS `title_id`,
    t.`title`                                 AS `title`,
    l.`borrowed_at`                           AS `borrowed_at`,
    l.`due_date`                              AS `due_date`,
    (l.`due_date` < CURDATE())                AS `is_overdue`,
    GREATEST(DATEDIFF(CURDATE(), l.`due_date`), 0) AS `overdue_days`,
    l.`operator_id`                           AS `operator_id`,
    l.`operator_role`                         AS `operator_role`
FROM `loans` l
JOIN `readers` r        ON r.`id` = l.`reader_id`
JOIN `library_items` i  ON i.`id` = l.`item_id`
JOIN `book_titles` t    ON t.`id` = i.`title_id`
WHERE l.`status` = 'ACTIVE';

-- ---------------------------------------------------------------------
-- 4. v_overdue_loans 逾期明细（罚款提示、逾期报表）
--    与 v_active_loans 的区别：只保留 due_date < 今天 的记录。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_overdue_loans` AS
SELECT
    v.`loan_id`,
    v.`reader_id`,
    v.`reader_no`,
    v.`reader_name`,
    v.`reader_category`,
    v.`barcode`,
    v.`title`,
    v.`borrowed_at`,
    v.`due_date`,
    v.`overdue_days`
FROM `v_active_loans` v
WHERE v.`due_date` < CURDATE();

-- ---------------------------------------------------------------------
-- 5. v_reader_profiles 读者档案（借阅额度、在借、逾期、欠费一屏可见）
--    用相关子查询而非多重 JOIN，避免 loans × fine_records 笛卡尔放大金额。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_reader_profiles` AS
SELECT
    r.`id`                AS `reader_id`,
    r.`reader_no`         AS `reader_no`,
    r.`name`              AS `name`,
    r.`reader_category`   AS `reader_category`,
    r.`registered_at`     AS `registered_at`,
    (SELECT c.`card_no`
       FROM `borrow_cards` c
      WHERE c.`reader_id` = r.`id`
        AND c.`deleted` = 0
        AND c.`status` <> 'CANCELLED'
      ORDER BY c.`id` DESC LIMIT 1)                 AS `card_no`,
    (SELECT c.`status`
       FROM `borrow_cards` c
      WHERE c.`reader_id` = r.`id`
        AND c.`deleted` = 0
        AND c.`status` <> 'CANCELLED'
      ORDER BY c.`id` DESC LIMIT 1)                 AS `card_status`,
    p.`max_books`                                   AS `max_books`,
    p.`loan_days`                                   AS `loan_days`,
    (SELECT COUNT(*) FROM `loans` l
      WHERE l.`reader_id` = r.`id` AND l.`status` = 'ACTIVE')            AS `active_loans`,
    (SELECT COUNT(*) FROM `loans` l
      WHERE l.`reader_id` = r.`id` AND l.`status` = 'ACTIVE'
        AND l.`due_date` < CURDATE())                                   AS `overdue_loans`,
    (SELECT COUNT(*) FROM `reservations` rv
      WHERE rv.`reader_id` = r.`id` AND rv.`status` IN ('WAITING','READY')) AS `active_reservations`,
    (SELECT COALESCE(SUM(f.`amount_cents`), 0) FROM `fine_records` f
      WHERE f.`reader_id` = r.`id` AND f.`status` = 'UNPAID')           AS `unpaid_cents`
FROM `readers` r
LEFT JOIN `borrow_policies` p ON p.`category` = r.`reader_category`
WHERE r.`deleted` = 0;

-- ---------------------------------------------------------------------
-- 6. v_reservation_queue 预约队列（窗口函数 ROW_NUMBER：每个标题的排队位次）
--    对应 BR-009 FIFO；馆员端「预约队列」按 title_id 分组展示。
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_reservation_queue` AS
SELECT
    rv.`id`                                                       AS `reservation_id`,
    rv.`title_id`                                                 AS `title_id`,
    t.`title`                                                     AS `title`,
    rv.`reader_id`                                                AS `reader_id`,
    r.`reader_no`                                                 AS `reader_no`,
    r.`name`                                                      AS `reader_name`,
    rv.`status`                                                   AS `status`,
    rv.`created_at`                                               AS `created_at`,
    rv.`ready_at`                                                 AS `ready_at`,
    rv.`expire_at`                                                AS `expire_at`,
    ROW_NUMBER() OVER (PARTITION BY rv.`title_id`
                       ORDER BY rv.`created_at` ASC, rv.`id` ASC)  AS `queue_position`,
    COUNT(*)     OVER (PARTITION BY rv.`title_id`)                AS `queue_size`
FROM `reservations` rv
JOIN `book_titles` t ON t.`id` = rv.`title_id`
JOIN `readers` r     ON r.`id` = rv.`reader_id`
WHERE rv.`status` IN ('WAITING','READY');

-- ---------------------------------------------------------------------
-- 7. v_fine_details 罚款明细（含读者、书名、条码，便于柜台核对）
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW `v_fine_details` AS
SELECT
    f.`id`               AS `fine_id`,
    f.`reader_id`        AS `reader_id`,
    r.`reader_no`        AS `reader_no`,
    r.`name`             AS `reader_name`,
    f.`loan_id`          AS `loan_id`,
    i.`barcode`          AS `barcode`,
    t.`title`            AS `title`,
    f.`item_type`        AS `item_type`,
    f.`overdue_days`     AS `overdue_days`,
    f.`daily_rate_cents` AS `daily_rate_cents`,
    f.`amount_cents`     AS `amount_cents`,
    f.`status`           AS `status`,
    f.`created_at`       AS `created_at`,
    f.`paid_at`          AS `paid_at`
FROM `fine_records` f
JOIN `readers` r       ON r.`id` = f.`reader_id`
JOIN `loans` l         ON l.`id` = f.`loan_id`
JOIN `library_items` i ON i.`id` = l.`item_id`
JOIN `book_titles` t   ON t.`id` = i.`title_id`;

-- ---------------------------------------------------------------------
-- 8. 自检（手工执行时打印；init_db/测试会自动跳过 SELECT）
-- ---------------------------------------------------------------------
SELECT 'v_available_books' AS view_name, COUNT(*) AS rows_n FROM v_available_books
UNION ALL SELECT 'v_title_inventory', COUNT(*) FROM v_title_inventory
UNION ALL SELECT 'v_active_loans', COUNT(*) FROM v_active_loans
UNION ALL SELECT 'v_overdue_loans', COUNT(*) FROM v_overdue_loans
UNION ALL SELECT 'v_reader_profiles', COUNT(*) FROM v_reader_profiles
UNION ALL SELECT 'v_reservation_queue', COUNT(*) FROM v_reservation_queue
UNION ALL SELECT 'v_fine_details', COUNT(*) FROM v_fine_details;
