# 数据库脚本与连接说明（组员 A 维护）

> 唯一事实来源：`db/mysql/01_schema.sql`。任何人不得手改库；结构变更走 A。

## 1. 脚本执行顺序

| 顺序 | 文件 | 作用 | 状态 |
| --- | --- | --- | --- |
| 1 | `00_create_db.sql` | 建库 + 建 3 个应用账号 + 授权 | ✅ 已执行 |
| 2 | `01_schema.sql` | 14 张表（11 核心 + 2 日志 + daily_stats）、外键、生成列、索引、CHECK | ✅ 已执行 |
| 3 | `07_seed.sql` | 种子数据 | ✅ 已执行 |
| 4 | `02_views.sql` | 7 个视图（T22） | ✅ 已执行 |
| 5 | `03_triggers.sql` | 4 个触发器（T24） | ✅ 已执行 |
| 6 | `04_procedures.sql` | 5 个存储过程（T25） | ✅ 已执行 |
| 7 | `05_functions.sql` | 3 个函数（T23） | ✅ 已执行 |
| 8 | `06_events.sql` | 2 个事件（T26） | ✅ 已执行 |
| 9 | `08_privileges.sql` | 权限定稿与校验（T27） | ✅ 已执行 |
| 10 | `09_demo_queries.sql` | 演示查询集（T28） | ✅ 已执行 |

```powershell
# 开发库
mysql -u root -p --default-character-set=utf8mb4 < db/mysql/00_create_db.sql
mysql -u root -p --default-character-set=utf8mb4 -D library_ms < db/mysql/01_schema.sql
mysql -u root -p --default-character-set=utf8mb4 -D library_ms < db/mysql/07_seed.sql

# 测试库（只建结构，数据由 pytest fixture 负责）
mysql -u root -p --default-character-set=utf8mb4 -D library_ms_test < db/mysql/01_schema.sql
```

## 2. 开发环境账号

| 账号 | 口令 | 权限 |
| --- | --- | --- |
| `lib_app` | `LibApp2024Dev` | `library_ms` 的 SELECT/INSERT/UPDATE/DELETE/EXECUTE；`library_ms_test.*` 全部（测试建表用） |
| `lib_clerk` | `LibClerk2024Dev` | `library_ms` 的 SELECT/INSERT/UPDATE/DELETE/EXECUTE |
| `lib_readonly` | `LibRead2024Dev` | `library_ms` 仅 SELECT |

> 以上仅为**开发/演示**口令，生产必须更换。root 口令只写 `.env`，**不进仓库**。

连接串（`.env` 中用，不要提交）：

```ini
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=library_ms
DB_USER=lib_app
DB_PASSWORD=LibApp2024Dev
TEST_DB_NAME=library_ms_test
DATABASE_URL=mysql+pymysql://lib_app:LibApp2024Dev@127.0.0.1:3306/library_ms?charset=utf8mb4
```

## 3. 环境记录（T00，2026-11-29 实测）

| 项 | 实测值 | 影响 |
| --- | --- | --- |
| 版本 | MySQL **8.0.35** Community | 与基线一致 |
| 登录 | `root@localhost` 可登录，具备 CREATE USER / EVENT / TRIGGER / ROUTINE | T03、T26 无需降级 |
| `character_set_server` | `utf8mb4` / `utf8mb4_0900_ai_ci` | 中文无乱码 |
| `event_scheduler` | **ON** | T26 事件可直接启用，无需降级为应用内任务 |
| `sql_mode` | `ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,...` | 视图/报表 `GROUP BY` 必须写全；严格模式拦截非法值 |
| `default_storage_engine` | InnoDB | 事务与行锁可用 |
| `lower_case_table_names` | **1** | 表名大小写不敏感，脚本统一小写 |
| `log_bin` | **ON** | ⚠️ 建函数/触发器时非 SUPER 用户需 `log_bin_trust_function_creators=1`；T23/T24 执行前先设置 |
| `transaction_isolation` | REPEATABLE-READ | 并发测试按此隔离级别设计 |

## 4. Python 环境（B 联调用）

- 项目虚拟环境：`library-management-ai/.venv`（`include-system-site-packages = true`，复用系统 Python 的 FastAPI/SQLAlchemy/pytest）。
- 已额外安装：`pymysql`、`cryptography`（caching_sha2_password 必需）、`bcrypt`、`pyjwt`。
- 启动服务请使用：`.venv\Scripts\python.exe -m uvicorn ...`，**不要用系统 python**（系统 python 没有 pymysql）。

### 4.1 测试库与并行开发（T09）

`pytest` 默认连接 `library_ms_test`：会话开始时执行 `01_schema.sql` 建表，每个用例前 TRUNCATE
全部 13 张表，因此**两个会话同时跑测试会互相清库**（表现为 “Table ... doesn't exist” 或死锁）。

多人/多会话并行时，各用各的测试库（已授权 `library_ms_test%` 通配）：

```powershell
# 一次性：建库（root）
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS library_ms_test_a CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"

# 跑测试时指定
$env:TEST_DB_NAME = 'library_ms_test_a'
.venv\Scripts\python.exe -m pytest -q
```

conftest 会断言库名以 `library_ms_test` 开头，**绝不会**连到开发库 `library_ms`。

### 4.2 空库一键重建（T08）

```powershell
$env:MYSQL_ROOT_PASSWORD = '***'          # 仅本机环境变量，不入库
.venv\Scripts\python.exe scripts/init_db.py --db library_ms --seed
.venv\Scripts\python.exe scripts/init_db.py --db library_ms_test --no-bootstrap
```

## 5. 设计要点（写报告可直接引用）

1. **部分唯一索引的 MySQL 替代**：`loans.active_item_id`、`borrow_cards.active_reader_id`、`reservations.active_key` 三个 `STORED` 生成列 + 唯一索引，实现「同一副本仅一条在借」「一人一有效证」「同一读者同一书仅一条有效预约」。
2. **逻辑删除后复用业务键**：`reader_no`/`card_no`/`barcode`/`staff_no` 用 `alive_*` 生成列唯一，删除后学号、条码、工号可重新使用。
3. **日期与金额**：日期一律 `DATE`/`DATETIME`；金额一律「分」`INT`（避免浮点误差）。
4. **外键**：统一 `ON DELETE RESTRICT`；`loans.operator_id` 为多态逻辑引用，不建物理外键。

## 6. 已验证的验收项
| 验收 | 结果 |
| --- | --- |
| 脚本在空库可重复执行 | ✅ 两个库均重建成功 |
| 二次借阅不报 1062 | ✅ 归还后再借成功；重复在借报 1062 |
| 注销后重办借阅证 | ✅ 成功；重复有效证报 1062 |
| 取消再约 | ✅ 成功；重复有效预约报 1062 |
| 逻辑删除后学号复用 | ✅ 成功 |
| CHECK 拦截非法状态 | ✅ 3819 |
| 外键拦截孤儿行 | ✅ 1452 |
| 只读用户 INSERT | ✅ 1142 拒绝 |
| 视图与基表一致 | ✅ 可借 80=80、逾期 9=9、欠费逐人核对一致 |
| 触发器 | ✅ 拒绝非法借阅（45000）、归还审计、罚款封顶、状态留痕 |
| 存储过程 | ✅ `sp_borrow_book` → `sp_return_book` 完成完整借还 |
| 事件 | ✅ 过期预约 5 秒内自动取消；`daily_stats` 刷新成功 |
| 演示查询 | ✅ 13 组全部可执行，EXPLAIN 命中 `idx_loans_reader_status` / `idx_items_barcode` |

## 7. ER 图

- `docs/db/ER.png`：总览（14 表 / 8 外键 / 关键列）
- `docs/db/ER-full.png`：全属性（含字段类型、PK/FK 标记）
- 生成命令：`.venv\Scripts\python.exe scripts/gen_er.py`（直读 `information_schema`，与 `01_schema.sql` 天然一致）
