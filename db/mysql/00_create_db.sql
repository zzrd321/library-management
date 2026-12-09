-- =====================================================================
-- 00_create_db.sql  ·  建库 / 建用户 / 基础授权
-- 项目：图书管理系统数据库大作业
-- 依据：docs/team 第二部分 T03；specs/13-database-design.md
-- 执行：mysql -u root -p < db/mysql/00_create_db.sql
-- 说明：
--   1. 本脚本可重复执行（IF NOT EXISTS + ALTER USER 重置口令）。
--   2. 应用口令仅用于开发/演示环境，生产必须更换；连接串写入 .env，不入库。
--   3. 不触碰本机已有的 dbem / sakila / university / world 等库。
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. 数据库
-- ---------------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS `library_ms`
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_0900_ai_ci;

CREATE DATABASE IF NOT EXISTS `library_ms_test`
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_0900_ai_ci;

-- ---------------------------------------------------------------------
-- 2. 应用账号（三个最小权限用户）
--    lib_app      : 应用运行时（DML + 调用存储过程）
--    lib_clerk    : 馆员工作台（DML + 调用存储过程）
--    lib_readonly : 报表 / 演示只读（仅 SELECT）
-- ---------------------------------------------------------------------
CREATE USER IF NOT EXISTS 'lib_app'@'%'      IDENTIFIED WITH caching_sha2_password BY 'LibApp2024Dev';
CREATE USER IF NOT EXISTS 'lib_clerk'@'%'    IDENTIFIED WITH caching_sha2_password BY 'LibClerk2024Dev';
CREATE USER IF NOT EXISTS 'lib_readonly'@'%' IDENTIFIED WITH caching_sha2_password BY 'LibRead2024Dev';

-- 重复执行时确保口令与预期一致
ALTER USER 'lib_app'@'%'      IDENTIFIED WITH caching_sha2_password BY 'LibApp2024Dev';
ALTER USER 'lib_clerk'@'%'    IDENTIFIED WITH caching_sha2_password BY 'LibClerk2024Dev';
ALTER USER 'lib_readonly'@'%' IDENTIFIED WITH caching_sha2_password BY 'LibRead2024Dev';

-- ---------------------------------------------------------------------
-- 3. 授权
-- ---------------------------------------------------------------------
-- 3.1 开发库：运行时只给 DML + EXECUTE（DDL 归 root，见协作规则「任何人不得手改库」）
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON `library_ms`.* TO 'lib_app'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON `library_ms`.* TO 'lib_clerk'@'%';

-- 3.2 测试库：pytest 需要重建表，故给 lib_app 测试库的 DDL；
--     用 lib_app.`library_ms_test%` 通配，允许多个并行会话各用独立测试库
--     （library_ms_test_a / _b ...），绝不扩到 library_ms。
GRANT ALL PRIVILEGES ON `library_ms_test`.* TO 'lib_app'@'%';
GRANT ALL PRIVILEGES ON `library_ms_test%`.* TO 'lib_app'@'%';

-- 3.3 只读账号：仅 SELECT（T27 验收：其 INSERT 必须失败）
GRANT SELECT ON `library_ms`.* TO 'lib_readonly'@'%';

FLUSH PRIVILEGES;

-- ---------------------------------------------------------------------
-- 4. 自检
-- ---------------------------------------------------------------------
SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
  FROM information_schema.SCHEMATA
 WHERE SCHEMA_NAME IN ('library_ms', 'library_ms_test');

SHOW GRANTS FOR 'lib_app'@'%';
SHOW GRANTS FOR 'lib_clerk'@'%';
SHOW GRANTS FOR 'lib_readonly'@'%';
