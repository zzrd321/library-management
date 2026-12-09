-- =====================================================================
-- 09_demo_queries.sql  ·  演示查询集（T28）
-- 用途：课程报告「SQL 演示」章节、答辩现场逐条执行；每条都可独立运行
-- 前提：已执行 00 → 01 → 07（种子数据），可选 02/03/04/05/06
-- 约定：注释里的「预期」基于 2026-11-29 的种子数据（50 读者 / 80 借阅 / 41 罚款）
-- =====================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------
-- 1. 多表连接：在借明细（读者 + 副本 + 书目）
--    预期：20 行，按应还日期升序，最早的是逾期记录
-- ---------------------------------------------------------------------
SELECT l.id AS loan_id, r.reader_no, r.name AS reader_name,
       i.barcode, t.title, l.borrowed_at, l.due_date,
       DATEDIFF(CURDATE(), l.due_date) AS overdue_days
  FROM loans l
  JOIN readers r       ON r.id = l.reader_id
  JOIN library_items i ON i.id = l.item_id
  JOIN book_titles t   ON t.id = i.title_id
 WHERE l.status = 'ACTIVE'
 ORDER BY l.due_date ASC
 LIMIT 10;

-- ---------------------------------------------------------------------
-- 2. 子查询（NOT EXISTS）：从未借过书的读者
--    预期：没有借阅记录的在册读者，条数随种子数据而定
-- ---------------------------------------------------------------------
SELECT r.reader_no, r.name, r.reader_category
  FROM readers r
 WHERE r.deleted = 0
   AND NOT EXISTS (SELECT 1 FROM loans l WHERE l.reader_id = r.id)
 ORDER BY r.reader_no
 LIMIT 10;

-- ---------------------------------------------------------------------
-- 3. 子查询（IN + 聚合）：有可借副本但当前全部在借的标题数（预约需求来源）
-- ---------------------------------------------------------------------
SELECT COUNT(*) AS titles_all_borrowed
  FROM book_titles t
 WHERE t.deleted = 0
   AND EXISTS (SELECT 1 FROM library_items i
                WHERE i.title_id = t.id AND i.deleted = 0)
   AND NOT EXISTS (SELECT 1 FROM library_items i
                    WHERE i.title_id = t.id AND i.deleted = 0 AND i.status = 'AVAILABLE');

-- ---------------------------------------------------------------------
-- 4. 聚合 + HAVING：按读者分类统计借阅量与逾期量
-- ---------------------------------------------------------------------
SELECT r.reader_category,
       COUNT(l.id)                                        AS loan_total,
       COALESCE(SUM(l.status = 'ACTIVE'), 0)               AS active_total,
       COALESCE(SUM(l.status = 'ACTIVE' AND l.due_date < CURDATE()), 0) AS overdue_total
  FROM readers r
  LEFT JOIN loans l ON l.reader_id = r.id
 WHERE r.deleted = 0
 GROUP BY r.reader_category
 ORDER BY loan_total DESC;

-- ---------------------------------------------------------------------
-- 5. 聚合 + 连接：各载体类型的罚款构成
-- ---------------------------------------------------------------------
SELECT f.item_type,
       COUNT(*)                          AS fine_count,
       SUM(f.overdue_days)               AS overdue_days_total,
       SUM(f.amount_cents)               AS amount_cents_total,
       ROUND(SUM(f.amount_cents) / 100, 2) AS amount_yuan
  FROM fine_records f
 GROUP BY f.item_type
 ORDER BY amount_cents_total DESC;

-- ---------------------------------------------------------------------
-- 6. 窗口函数 ROW_NUMBER：每个标题的借阅次数排名（取每本书前 3）
-- ---------------------------------------------------------------------
SELECT title_id, title, loan_count, rn
  FROM (
        SELECT t.id AS title_id, t.title, COUNT(*) AS loan_count,
               ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, t.id) AS rn
          FROM loans l
          JOIN library_items i ON i.id = l.item_id
          JOIN book_titles t   ON t.id = i.title_id
         GROUP BY t.id, t.title
       ) ranked
 WHERE rn <= 3;

-- ---------------------------------------------------------------------
-- 7. 窗口函数 LAG：月度借阅量与环比
-- ---------------------------------------------------------------------
WITH monthly AS (
    SELECT DATE_FORMAT(l.borrowed_at, '%Y-%m') AS ym, COUNT(*) AS loans
      FROM loans l
     GROUP BY DATE_FORMAT(l.borrowed_at, '%Y-%m')
)
SELECT ym, loans,
       LAG(loans) OVER (ORDER BY ym) AS prev_month,
       loans - LAG(loans) OVER (ORDER BY ym) AS delta
  FROM monthly
 ORDER BY ym;

-- ---------------------------------------------------------------------
-- 8. CTE + 排名：欠费金额 TOP5 读者
-- ---------------------------------------------------------------------
WITH unpaid AS (
    SELECT f.reader_id, SUM(f.amount_cents) AS cents
      FROM fine_records f
     WHERE f.status = 'UNPAID'
     GROUP BY f.reader_id
)
SELECT r.reader_no, r.name, u.cents AS unpaid_cents,
       ROUND(u.cents / 100, 2) AS unpaid_yuan,
       RANK() OVER (ORDER BY u.cents DESC) AS rank_no
  FROM unpaid u
  JOIN readers r ON r.id = u.reader_id
 ORDER BY u.cents DESC
 LIMIT 5;

-- ---------------------------------------------------------------------
-- 9. 视图：读者档案中的高风险读者（逾期 + 欠费）
-- ---------------------------------------------------------------------
SELECT reader_no, name, reader_category, active_loans, overdue_loans,
       ROUND(unpaid_cents / 100, 2) AS unpaid_yuan
  FROM v_reader_profiles
 WHERE overdue_loans > 0 OR unpaid_cents > 0
 ORDER BY overdue_loans DESC, unpaid_cents DESC
 LIMIT 10;

-- ---------------------------------------------------------------------
-- 10. 执行计划：借阅按「读者 + 状态」查询应命中复合索引
--     预期：key = idx_loans_reader_status
-- ---------------------------------------------------------------------
EXPLAIN
SELECT l.id, l.due_date
  FROM loans l
 WHERE l.reader_id = 4 AND l.status = 'ACTIVE';

-- ---------------------------------------------------------------------
-- 11. 执行计划：条码精确查询应命中唯一索引
--     预期：key = uq_items_alive_barcode
-- ---------------------------------------------------------------------
EXPLAIN
SELECT i.id, i.title_id, i.status
  FROM library_items i
 WHERE i.barcode = 'B202600001';

-- ---------------------------------------------------------------------
-- 12. 事务与回滚：演示「续借失败整体撤销」
--     预期：提交前读者 4 的在借记录被改、回滚后恢复原值
-- ---------------------------------------------------------------------
START TRANSACTION;

SELECT COUNT(*) AS before_returned FROM loans WHERE status = 'RETURNED';

UPDATE library_items SET status = 'UNAVAILABLE' WHERE id = 1;

SELECT status AS during_txn FROM library_items WHERE id = 1;

ROLLBACK;

SELECT status AS after_rollback FROM library_items WHERE id = 1;

-- ---------------------------------------------------------------------
-- 13. 事务与回滚：调用存储过程借书后撤销（演示过程可回滚）
-- ---------------------------------------------------------------------
START TRANSACTION;
SET @rid = (SELECT r.id FROM readers r
             JOIN borrow_cards c ON c.reader_id = r.id AND c.status = 'ACTIVE' AND c.deleted = 0
            WHERE r.deleted = 0
              AND NOT EXISTS (SELECT 1 FROM loans l WHERE l.reader_id = r.id AND l.status = 'ACTIVE')
              AND NOT EXISTS (SELECT 1 FROM fine_records f WHERE f.reader_id = r.id AND f.status = 'UNPAID')
            ORDER BY r.id LIMIT 1);
SET @bc = (SELECT barcode FROM library_items WHERE status = 'AVAILABLE' AND deleted = 0 ORDER BY id LIMIT 1);

CALL sp_borrow_book(@rid, @bc, 1, 'LIBRARIAN', @lid, @msg);
SELECT @msg AS borrow_message, @lid AS new_loan_id;

ROLLBACK;
SELECT COUNT(*) AS loan_exists_after_rollback FROM loans WHERE id = @lid;
