-- =====================================================================
-- 08_privileges.sql  ·  权限定稿与校验（T27）
-- 依据：团队任务文档 T27；最小权限原则
-- 三个账号（口令见 00_create_db.sql，仅开发/演示环境）：
--   lib_app      应用运行时：DML + EXECUTE（存储过程）
--   lib_clerk    馆员工作台：DML + EXECUTE
--   lib_readonly 报表/演示：仅 SELECT
-- 说明：
--   1. GRANT 幂等，可重复执行；
--   2. 不授予 lib_app 任何 DDL / EVENT / TRIGGER 权限：结构与事件由 root 维护；
--   3. 测试库用 library_ms_test% 通配授权，支持并行会话各自建库；
--   4. 末尾的校验查询可直接用于验收（只读账号写入必须失败）。
-- =====================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------
-- 1. 应用账号
-- ---------------------------------------------------------------------
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'lib_app'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON `library_ms`.* TO 'lib_app'@'%';
GRANT ALL PRIVILEGES ON `library_ms_test%`.* TO 'lib_app'@'%';

-- ---------------------------------------------------------------------
-- 2. 馆员账号
-- ---------------------------------------------------------------------
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'lib_clerk'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON `library_ms`.* TO 'lib_clerk'@'%';

-- ---------------------------------------------------------------------
-- 3. 只读账号
-- ---------------------------------------------------------------------
REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'lib_readonly'@'%';
GRANT SELECT ON `library_ms`.* TO 'lib_readonly'@'%';

FLUSH PRIVILEGES;

-- ---------------------------------------------------------------------
-- 4. 验收查询
-- ---------------------------------------------------------------------
SELECT 'lib_app' AS account, PRIVILEGE_TYPE
  FROM information_schema.SCHEMA_PRIVILEGES
 WHERE GRANTEE = "'lib_app'@'%'" AND TABLE_SCHEMA = 'library_ms'
 ORDER BY PRIVILEGE_TYPE;

SELECT 'lib_readonly' AS account, PRIVILEGE_TYPE
  FROM information_schema.SCHEMA_PRIVILEGES
 WHERE GRANTEE = "'lib_readonly'@'%'" AND TABLE_SCHEMA = 'library_ms'
 ORDER BY PRIVILEGE_TYPE;

SHOW GRANTS FOR 'lib_app'@'%';
SHOW GRANTS FOR 'lib_clerk'@'%';
SHOW GRANTS FOR 'lib_readonly'@'%';
