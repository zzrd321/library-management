-- =====================================================================
-- 04_procedures.sql  ·  存储过程（T25）
-- 依据：团队任务文档 T25；BR-002/005/008/003/004/009
-- 五个过程：
--   1) sp_borrow_book   借书（校验证件/额度/逾期/副本，落借阅并占副本）
--   2) sp_return_book   还书（回写归还、释放副本、按规则生成罚款）
--   3) sp_calc_fine     算罚款（封装 fn_fine_amount，供前端试算）
--   4) sp_monthly_report 月度报表（借阅、罚款、热门书三张结果集）
--   5) sp_reader_profile 读者画像（档案 + 在借明细）
-- 说明：
--   - 事务由调用方控制：过程内只做 DML，失败用 SIGNAL 抛业务错误；
--   - 触发器（归还审计/罚款封顶）会自动介入，过程不再重复实现。
-- =====================================================================

SET NAMES utf8mb4;

DROP PROCEDURE IF EXISTS `sp_borrow_book`;
DROP PROCEDURE IF EXISTS `sp_return_book`;
DROP PROCEDURE IF EXISTS `sp_calc_fine`;
DROP PROCEDURE IF EXISTS `sp_monthly_report`;
DROP PROCEDURE IF EXISTS `sp_reader_profile`;

DELIMITER $$

-- ---------------------------------------------------------------------
-- 1. 借书
-- ---------------------------------------------------------------------
CREATE PROCEDURE `sp_borrow_book`(
    IN  p_reader_id     INT UNSIGNED,
    IN  p_barcode       VARCHAR(32),
    IN  p_operator_id   INT UNSIGNED,
    IN  p_operator_role VARCHAR(16),
    OUT p_loan_id       INT UNSIGNED,
    OUT p_message       VARCHAR(100)
)
BEGIN
    DECLARE v_category   VARCHAR(16) DEFAULT NULL;
    DECLARE v_card_status VARCHAR(16) DEFAULT NULL;
    DECLARE v_max_books  INT DEFAULT NULL;
    DECLARE v_loan_days  INT DEFAULT NULL;
    DECLARE v_active     INT DEFAULT 0;
    DECLARE v_overdue    INT DEFAULT 0;
    DECLARE v_item_id    INT UNSIGNED DEFAULT NULL;
    DECLARE v_item_status VARCHAR(16) DEFAULT NULL;

    SELECT r.`reader_category` INTO v_category
      FROM `readers` r WHERE r.`id` = p_reader_id AND r.`deleted` = 0;
    IF v_category IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：读者不存在或已删除';
    END IF;

    SELECT c.`status` INTO v_card_status
      FROM `borrow_cards` c
     WHERE c.`reader_id` = p_reader_id AND c.`deleted` = 0 AND c.`status` <> 'CANCELLED'
     ORDER BY c.`id` DESC LIMIT 1;
    IF v_card_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：无有效借阅证';
    END IF;
    IF v_card_status <> 'ACTIVE' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：借阅证状态不可借';
    END IF;

    SELECT p.`max_books`, p.`loan_days` INTO v_max_books, v_loan_days
      FROM `borrow_policies` p WHERE p.`category` = v_category;

    SELECT COUNT(*) INTO v_active
      FROM `loans` l WHERE l.`reader_id` = p_reader_id AND l.`status` = 'ACTIVE';
    IF v_max_books IS NOT NULL AND v_active >= v_max_books THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：已达借阅上限';
    END IF;

    SELECT COUNT(*) INTO v_overdue
      FROM `loans` l
     WHERE l.`reader_id` = p_reader_id AND l.`status` = 'ACTIVE' AND l.`due_date` < CURDATE();
    IF v_overdue > 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：存在逾期未还记录';
    END IF;

    SELECT i.`id`, i.`status` INTO v_item_id, v_item_status
      FROM `library_items` i WHERE i.`barcode` = p_barcode AND i.`deleted` = 0;
    IF v_item_id IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：副本不存在';
    END IF;
    IF v_item_status <> 'AVAILABLE' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：副本当前不可借';
    END IF;

    UPDATE `library_items`
       SET `status` = 'BORROWED', `version` = `version` + 1
     WHERE `id` = v_item_id AND `status` = 'AVAILABLE';
    IF ROW_COUNT() = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借书失败：副本已被他人借出，请重试';
    END IF;

    INSERT INTO `loans`
        (`reader_id`, `item_id`, `borrowed_at`, `due_date`, `returned_at`,
         `status`, `operator_id`, `operator_role`, `created_at`, `version`)
    VALUES
        (p_reader_id, v_item_id, CURDATE(),
         DATE_ADD(CURDATE(), INTERVAL COALESCE(v_loan_days, 30) DAY), NULL,
         'ACTIVE', p_operator_id, p_operator_role, NOW(), 0);

    SET p_loan_id = LAST_INSERT_ID();
    SET p_message = CONCAT('借阅成功，应还日期 ', DATE_ADD(CURDATE(), INTERVAL COALESCE(v_loan_days, 30) DAY));
END$$

-- ---------------------------------------------------------------------
-- 2. 还书
-- ---------------------------------------------------------------------
CREATE PROCEDURE `sp_return_book`(
    IN  p_loan_id   INT UNSIGNED,
    OUT p_overdue_days INT,
    OUT p_fine_cents   INT,
    OUT p_message      VARCHAR(100)
)
BEGIN
    DECLARE v_reader_id INT UNSIGNED DEFAULT NULL;
    DECLARE v_item_id   INT UNSIGNED DEFAULT NULL;
    DECLARE v_due_date  DATE DEFAULT NULL;
    DECLARE v_status    VARCHAR(16) DEFAULT NULL;
    DECLARE v_item_type VARCHAR(16) DEFAULT NULL;

    SELECT l.`reader_id`, l.`item_id`, l.`due_date`, l.`status`
      INTO v_reader_id, v_item_id, v_due_date, v_status
      FROM `loans` l WHERE l.`id` = p_loan_id;

    IF v_reader_id IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '还书失败：借阅记录不存在';
    END IF;
    IF v_status <> 'ACTIVE' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '还书失败：该记录已归还';
    END IF;

    SET p_overdue_days = GREATEST(DATEDIFF(CURDATE(), v_due_date), 0);

    UPDATE `loans`
       SET `status` = 'RETURNED', `returned_at` = CURDATE(), `version` = `version` + 1
     WHERE `id` = p_loan_id AND `status` = 'ACTIVE';

    UPDATE `library_items`
       SET `status` = 'AVAILABLE', `version` = `version` + 1
     WHERE `id` = v_item_id AND `status` = 'BORROWED';

    IF p_overdue_days > 0 THEN
        SELECT i.`item_type` INTO v_item_type
          FROM `library_items` i WHERE i.`id` = v_item_id;

        SET p_fine_cents = fn_fine_amount(v_item_type, p_overdue_days);

        INSERT INTO `fine_records`
            (`loan_id`, `reader_id`, `item_type`, `overdue_days`,
             `daily_rate_cents`, `amount_cents`, `status`, `created_at`)
        VALUES
            (p_loan_id, v_reader_id, v_item_type, p_overdue_days,
             (SELECT f.`daily_rate_cents` FROM `fine_rules` f WHERE f.`item_type` = v_item_type),
             p_fine_cents, 'UNPAID', NOW());
    ELSE
        SET p_fine_cents = 0;
    END IF;

    SET p_message = IF(p_overdue_days > 0,
                       CONCAT('归还成功，逾期 ', p_overdue_days, ' 天，罚款 ', p_fine_cents, ' 分'),
                       '归还成功，未逾期');
END$$

-- ---------------------------------------------------------------------
-- 3. 算罚款（试算，不落库）
-- ---------------------------------------------------------------------
CREATE PROCEDURE `sp_calc_fine`(
    IN  p_item_type    VARCHAR(16),
    IN  p_overdue_days INT,
    OUT p_amount_cents INT
)
BEGIN
    SET p_amount_cents = fn_fine_amount(p_item_type, GREATEST(p_overdue_days, 0));
END$$

-- ---------------------------------------------------------------------
-- 4. 月度报表：借阅概览 + 罚款概览 + 热门书 TOP5
-- ---------------------------------------------------------------------
CREATE PROCEDURE `sp_monthly_report`(
    IN p_year  INT,
    IN p_month INT
)
BEGIN
    SELECT COUNT(*)                                   AS `total_loans`,
           COALESCE(SUM(l.`status` = 'RETURNED'), 0)  AS `returned_loans`,
           COALESCE(SUM(l.`status` = 'ACTIVE'), 0)    AS `active_loans`,
           COUNT(DISTINCT l.`reader_id`)              AS `distinct_readers`
      FROM `loans` l
     WHERE YEAR(l.`borrowed_at`) = p_year AND MONTH(l.`borrowed_at`) = p_month;

    SELECT COUNT(*)                                   AS `fine_count`,
           COALESCE(SUM(f.`amount_cents`), 0)         AS `fine_total_cents`,
           COALESCE(SUM(f.`status` = 'PAID'), 0)      AS `paid_count`
      FROM `fine_records` f
     WHERE YEAR(f.`created_at`) = p_year AND MONTH(f.`created_at`) = p_month;

    SELECT t.`id` AS `title_id`, t.`title`, COUNT(*) AS `loan_count`
      FROM `loans` l
      JOIN `library_items` i ON i.`id` = l.`item_id`
      JOIN `book_titles` t   ON t.`id` = i.`title_id`
     WHERE YEAR(l.`borrowed_at`) = p_year AND MONTH(l.`borrowed_at`) = p_month
     GROUP BY t.`id`, t.`title`
     ORDER BY `loan_count` DESC, t.`id` ASC
     LIMIT 5;
END$$

-- ---------------------------------------------------------------------
-- 5. 读者画像：档案 + 在借明细 + 未缴罚款
-- ---------------------------------------------------------------------
CREATE PROCEDURE `sp_reader_profile`(IN p_reader_id INT UNSIGNED)
BEGIN
    SELECT * FROM `v_reader_profiles` p WHERE p.`reader_id` = p_reader_id;

    SELECT v.`loan_id`, v.`barcode`, v.`title`, v.`borrowed_at`, v.`due_date`,
           v.`is_overdue`, v.`overdue_days`
      FROM `v_active_loans` v
     WHERE v.`reader_id` = p_reader_id
     ORDER BY v.`due_date` ASC;

    SELECT v.`fine_id`, v.`title`, v.`overdue_days`, v.`amount_cents`, v.`status`, v.`created_at`
      FROM `v_fine_details` v
     WHERE v.`reader_id` = p_reader_id AND v.`status` = 'UNPAID'
     ORDER BY v.`fine_id` DESC;
END$$

DELIMITER ;

-- ---------------------------------------------------------------------
-- 自检清单
-- ---------------------------------------------------------------------
SELECT ROUTINE_NAME, ROUTINE_TYPE
  FROM information_schema.ROUTINES
 WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_TYPE = 'PROCEDURE'
 ORDER BY ROUTINE_NAME;
