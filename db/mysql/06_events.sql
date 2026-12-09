-- =====================================================================
-- 06_events.sql  ·  事件调度（T26）
-- 依据：团队任务文档 T26；BR-010（保留期 3 天）、仪表盘趋势数据
-- 两个事件：
--   1) ev_release_expired_reservations  每 10 分钟：释放 READY 但已过保留期的预约
--   2) ev_daily_stats_refresh           每日 00:05：刷新 daily_stats 快照
-- 前置条件：
--   - event_scheduler = ON（本机实测已 ON；改全局变量需 root：SET GLOBAL event_scheduler=ON）
--   - 创建事件需要 EVENT 权限（root 或显式授权；lib_app 没有，属预期最小权限）
-- 降级说明：
--   若拿不到 EVENT 权限，事件脚本仍保留用于报告；应用侧可改由定时任务执行同样的
--   UPDATE / REPLACE 语句（见 docs/team A 部分风险 3）。
-- =====================================================================

SET NAMES utf8mb4;

DROP EVENT IF EXISTS `ev_release_expired_reservations`;
DROP EVENT IF EXISTS `ev_daily_stats_refresh`;

-- ---------------------------------------------------------------------
-- 1. 过期预约释放（BR-010：READY 后 3 天未取书 → 取消）
--    单语句，无需 DELIMITER。
-- ---------------------------------------------------------------------
CREATE EVENT `ev_release_expired_reservations`
ON SCHEDULE EVERY 10 MINUTE
STARTS CURRENT_TIMESTAMP
ON COMPLETION PRESERVE
ENABLE
DO
UPDATE `reservations`
   SET `status` = 'CANCELLED',
       `version` = `version` + 1
 WHERE `status` = 'READY'
   AND `expire_at` IS NOT NULL
   AND `expire_at` < NOW();

-- ---------------------------------------------------------------------
-- 2. 每日统计刷新（REPLACE 保证同一天重复刷新幂等）
-- ---------------------------------------------------------------------
CREATE EVENT `ev_daily_stats_refresh`
ON SCHEDULE EVERY 1 DAY
STARTS (TIMESTAMP(CURDATE()) + INTERVAL 1 DAY + INTERVAL 5 MINUTE)
ON COMPLETION PRESERVE
ENABLE
DO
REPLACE INTO `daily_stats`
    (`stat_date`, `loans_count`, `returns_count`, `new_readers`, `overdue_count`, `fines_cents`, `updated_at`)
SELECT CURDATE(),
       (SELECT COUNT(*) FROM `loans`    WHERE `borrowed_at` = CURDATE()),
       (SELECT COUNT(*) FROM `loans`    WHERE `returned_at` = CURDATE()),
       (SELECT COUNT(*) FROM `readers`  WHERE `registered_at` = CURDATE() AND `deleted` = 0),
       (SELECT COUNT(*) FROM `loans`    WHERE `status` = 'ACTIVE' AND `due_date` < CURDATE()),
       (SELECT COALESCE(SUM(`amount_cents`), 0) FROM `fine_records` WHERE DATE(`created_at`) = CURDATE()),
       NOW();

-- ---------------------------------------------------------------------
-- 自检：事件列表与调度器状态
-- ---------------------------------------------------------------------
SELECT EVENT_NAME, STATUS, INTERVAL_VALUE, INTERVAL_FIELD, LAST_EXECUTED
  FROM information_schema.EVENTS
 WHERE EVENT_SCHEMA = DATABASE()
 ORDER BY EVENT_NAME;

SELECT @@event_scheduler AS event_scheduler;
