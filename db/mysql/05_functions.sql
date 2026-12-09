-- =====================================================================
-- 05_functions.sql  ·  函数（T23）
-- 依据：团队任务文档 T23；BR-002 / BR-005 / BR-003·BR-004
-- 说明：
--   1. MySQL 8.0 不支持 CREATE OR REPLACE FUNCTION，故先 DROP IF EXISTS；
--   2. 全部为单表达式 RETURN，无 BEGIN...END，便于任何客户端按 ; 切分执行；
--   3. 声明 DETERMINISTIC / READS SQL DATA：在 log_bin=ON 时非 SUPER 用户
--      也能创建（否则需 log_bin_trust_function_creators=1）；
--   4. 金额单位仍为「分」。
-- =====================================================================

SET NAMES utf8mb4;

DROP FUNCTION IF EXISTS `fn_active_loan_count`;
DROP FUNCTION IF EXISTS `fn_overdue_days`;
DROP FUNCTION IF EXISTS `fn_fine_amount`;

-- ---------------------------------------------------------------------
-- fn_active_loan_count(reader_id)：读者当前在借册数（BR-002 额度判定）
-- ---------------------------------------------------------------------
CREATE FUNCTION `fn_active_loan_count`(p_reader_id INT UNSIGNED)
RETURNS INT
READS SQL DATA
RETURN (
    SELECT COUNT(*)
      FROM `loans` l
     WHERE l.`reader_id` = p_reader_id
       AND l.`status` = 'ACTIVE'
);

-- ---------------------------------------------------------------------
-- fn_overdue_days(due_date, ref_date)：逾期自然日数，未逾期返回 0（BR-005）
-- ---------------------------------------------------------------------
CREATE FUNCTION `fn_overdue_days`(p_due_date DATE, p_ref_date DATE)
RETURNS INT
DETERMINISTIC
RETURN GREATEST(DATEDIFF(p_ref_date, p_due_date), 0);

-- ---------------------------------------------------------------------
-- fn_fine_amount(item_type, overdue_days)：按罚款规则算金额并封顶（BR-003/BR-004）
--   规则缺失时返回 0，避免 NULL 传播到金额字段。
-- ---------------------------------------------------------------------
CREATE FUNCTION `fn_fine_amount`(p_item_type VARCHAR(16), p_overdue_days INT)
RETURNS INT
READS SQL DATA
RETURN COALESCE(
    (SELECT LEAST(p_overdue_days * r.`daily_rate_cents`, r.`cap_cents`)
       FROM `fine_rules` r
      WHERE r.`item_type` = p_item_type),
    0
);

-- ---------------------------------------------------------------------
-- 自检（手工执行时打印）
-- ---------------------------------------------------------------------
SELECT `fn_overdue_days`('2026-11-01', '2026-11-29') AS overdue_days,   -- 28
       `fn_overdue_days`('2026-12-10', '2026-11-29') AS not_overdue,    -- 0
       `fn_fine_amount`('CHINESE_BOOK', 10)         AS fine_200,        -- 200 分
       `fn_fine_amount`('CHINESE_BOOK', 1000)       AS fine_capped,     -- 5000 分（封顶）
       `fn_fine_amount`('UNKNOWN_TYPE', 10)         AS fine_missing;    -- 0
