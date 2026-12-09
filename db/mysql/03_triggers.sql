-- =====================================================================
-- 03_triggers.sql  ·  触发器与审计日志（T24）
-- 依据：团队任务文档 T24；BR-014（留痕）、BR-004（罚款封顶）
-- 四个触发器：
--   1) trg_loans_before_insert    借阅前校验（读者/副本存在且未逻辑删除）
--   2) trg_loans_after_update     归还审计（ACTIVE→RETURNED 写 operation_logs）
--   3) trg_fine_records_before_insert  罚款封顶（按 fine_rules.cap_cents 截断）
--   4) trg_items_after_update     副本状态留痕（status 变化写 operation_logs）
-- 说明：
--   - 使用 DELIMITER $$ 包裹 BEGIN...END；scripts/init_db.py 的切分器同样支持；
--   - 唯一性仍由生成列 + 唯一索引兜底，触发器只做「可读的拒绝理由」与审计。
-- =====================================================================

SET NAMES utf8mb4;

DROP TRIGGER IF EXISTS `trg_loans_before_insert`;
DROP TRIGGER IF EXISTS `trg_loans_after_update`;
DROP TRIGGER IF EXISTS `trg_fine_records_before_insert`;
DROP TRIGGER IF EXISTS `trg_items_after_update`;

DELIMITER $$

-- ---------------------------------------------------------------------
-- 1. 借阅前校验
-- ---------------------------------------------------------------------
CREATE TRIGGER `trg_loans_before_insert`
BEFORE INSERT ON `loans`
FOR EACH ROW
BEGIN
    DECLARE v_reader_deleted TINYINT UNSIGNED DEFAULT NULL;
    DECLARE v_item_deleted   TINYINT UNSIGNED DEFAULT NULL;

    SELECT r.`deleted` INTO v_reader_deleted
      FROM `readers` r WHERE r.`id` = NEW.`reader_id`;

    IF v_reader_deleted IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借阅失败：读者不存在';
    END IF;
    IF v_reader_deleted <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借阅失败：读者已注销';
    END IF;

    SELECT i.`deleted` INTO v_item_deleted
      FROM `library_items` i WHERE i.`id` = NEW.`item_id`;

    IF v_item_deleted IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借阅失败：副本不存在';
    END IF;
    IF v_item_deleted <> 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '借阅失败：副本已剔旧';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 2. 归还审计：仅记录「首次由 ACTIVE 变为 RETURNED」的事件
-- ---------------------------------------------------------------------
CREATE TRIGGER `trg_loans_after_update`
AFTER UPDATE ON `loans`
FOR EACH ROW
BEGIN
    IF NEW.`status` = 'RETURNED' AND OLD.`status` <> 'RETURNED' THEN
        INSERT INTO `operation_logs`
            (`table_name`, `row_id`, `action`, `operator_id`, `operator_role`,
             `old_value`, `new_value`, `remark`)
        VALUES
            ('loans', NEW.`id`, 'UPDATE', NEW.`operator_id`, NEW.`operator_role`,
             JSON_OBJECT('status', OLD.`status`, 'returned_at', OLD.`returned_at`),
             JSON_OBJECT('status', NEW.`status`, 'returned_at', NEW.`returned_at`),
             '归还审计');
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 3. 罚款封顶：超过 fine_rules.cap_cents 的金额被截断；PAID 但未填 paid_at 时补当前时间
-- ---------------------------------------------------------------------
CREATE TRIGGER `trg_fine_records_before_insert`
BEFORE INSERT ON `fine_records`
FOR EACH ROW
BEGIN
    DECLARE v_cap INT UNSIGNED DEFAULT NULL;

    SELECT f.`cap_cents` INTO v_cap
      FROM `fine_rules` f WHERE f.`item_type` = NEW.`item_type`;

    IF v_cap IS NOT NULL AND NEW.`amount_cents` > v_cap THEN
        SET NEW.`amount_cents` = v_cap;
    END IF;

    IF NEW.`status` = 'PAID' AND NEW.`paid_at` IS NULL THEN
        SET NEW.`paid_at` = NOW();
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 4. 副本状态留痕：status 变化写审计日志
-- ---------------------------------------------------------------------
CREATE TRIGGER `trg_items_after_update`
AFTER UPDATE ON `library_items`
FOR EACH ROW
BEGIN
    IF NEW.`status` <> OLD.`status` THEN
        INSERT INTO `operation_logs`
            (`table_name`, `row_id`, `action`, `operator_id`, `operator_role`,
             `old_value`, `new_value`, `remark`)
        VALUES
            ('library_items', NEW.`id`, 'UPDATE', NULL, NULL,
             JSON_OBJECT('status', OLD.`status`),
             JSON_OBJECT('status', NEW.`status`),
             '副本状态留痕');
    END IF;
END$$

DELIMITER ;

-- ---------------------------------------------------------------------
-- 自检清单
-- ---------------------------------------------------------------------
SELECT TRIGGER_NAME, EVENT_MANIPULATION, EVENT_OBJECT_TABLE, ACTION_TIMING
  FROM information_schema.TRIGGERS
 WHERE TRIGGER_SCHEMA = DATABASE()
 ORDER BY TRIGGER_NAME;
