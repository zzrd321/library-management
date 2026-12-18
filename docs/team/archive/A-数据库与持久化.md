# 组员 A · 数据库与持久化负责人

| 项 | 内容 |
| --- | --- |
| 角色 | 数据库与持久化负责人 |
| 代号 | A |
| 负责周期 | D1–D7（D8–D10 支援） |
| 任务范围 | T00、T03–T09、T22–T28、T43 |
| 上游输入 | 组长提供的 MySQL root 账号；`specs/13-database-design.md`、`specs/05-domain-model.md` |
| 下游接收方 | B（库与连接）、C/D（视图与过程）、E（ER 图与数据字典） |

---

## 1. 你要做什么

**负责**：MySQL 库与用户、全部 DDL、种子数据、SQLAlchemy 连接层与方言适配、视图/函数/触发器/存储过程/事件/权限、演示 SQL、ER 图。

**不负责**：业务 API 逻辑、前端页面、课程报告主笔（只提供素材）。

### 任务清单（按执行顺序）

| 顺序 | 天 | 任务 | 具体内容 | 产出 | 完成标志 |
| --- | --- | --- | --- | --- | --- |
| 1 | D1 | T00 | 核验 root 登录、版本、字符集、时区、`event_scheduler` | 环境记录 | 能建库、建用户 |
| 2 | D1 | T03 | `00_create_db.sql`：`library_ms`、`library_ms_test`、`lib_app`/`lib_clerk`/`lib_readonly` | SQL 脚本 | `SHOW GRANTS` 正确 |
| 3 | D1–D2 | T04 | `01_schema.sql`：11 张核心表 + `operation_logs`、`import_logs` + 外键 + 生成列 + 索引 + CHECK | DDL 脚本 | Workbench 逆向结果与脚本一致 |
| 4 | D2 | T05 | `07_seed.sql`：5+5 规则、3 个账号、50 读者、30 标题、100 副本、80 借阅、20 预约、罚款 | 种子脚本 | 行数达标，页面/图表有数据 |
| 5 | D2–D3 | T06 | `src/config.py` + `db.py` 改 MySQL：`mysql+pymysql`、`pool_pre_ping`、charset、时区；删 PRAGMA 与 `check_same_thread` | 连接层代码 | 服务启动，`/health` 返回 200 |
| 6 | D3 | T07 | 3 处 `sqlite_where` 改生成列；日期改 `DATE`/`DATETIME`；8 个 mapper 适配；删 `create_all` | 代码 | 二次借阅、注销重办、取消再约均不报 1062 |
| 7 | D3 | T08 | `scripts/init_db.py` 按序执行 SQL，替代 `seed.py` | 初始化脚本 | 空库一条命令重建 |
| 8 | D3 | T09 | 4 个 conftest 与 `test_orm_schema` 迁移 MySQL 测试库 | 测试代码 | `pytest` 全绿 |
| 9 | D4 | T22 | 6–8 个视图：可借图书、在借明细、逾期、读者档案、预约队列（`ROW_NUMBER`）、罚款明细 | `02_views.sql` | 查询结果与业务一致 |
| 10 | D4 | T23 | 3 个函数：在借数、逾期天数、罚款金额 | `05_functions.sql` | 与代码计算结果一致 |
| 11 | D4–D5 | T24 | 4 个触发器：借阅前校验、归还审计、罚款封顶、状态留痕 | `03_triggers.sql` | 非法插入被拒，日志有记录 |
| 12 | D5 | T25 | 5 个存储过程：借书、还书、算罚款、月度报表、读者画像 | `04_procedures.sql` | `CALL` 可完成一次完整借还 |
| 13 | D6 | T26 | 2 个事件：过期预约释放、每日统计刷新 | `06_events.sql` | 到点执行；无 root 则降级 |
| 14 | D6 | T27 | 3 个权限用户 + `GRANT` | `08_privileges.sql` | 只读用户不能写 |
| 15 | D6 | T28 | 演示查询集：连接、子查询、聚合、窗口、CTE、`EXPLAIN`、事务/回滚 | `09_demo_queries.sql` | 每条可执行、有预期结果 |
| 16 | D7 | T43 | Workbench 正向/逆向工程生成 ER 图 | `ER.png` + DDL | 与 `01_schema.sql` 一致 |
| 17 | D8–D10 | — | 支援联调、修复数据问题、补报告数据库章节 | — | 无阻塞 |

### T04 必须提前定下的两个设计决策

1. **部分唯一索引替代**：`loans.active_item_id`、`borrow_cards.active_reader_id`、`reservations.active_key` 三个 `STORED` 生成列 + 唯一索引。
2. **逻辑删除与唯一键冲突**：`reader_no`、`card_no`、`barcode`、`staff_no` 建议改为“仅未删除时唯一”的生成列，避免删除后无法复用。

---

## 2. 你先做什么（前三步）

1. **D1 09:30**：拿到 root 账号，执行并截图发群：
   ```sql
   SELECT VERSION();
   SHOW VARIABLES LIKE 'event_scheduler';
   SHOW VARIABLES LIKE 'character_set_server';
   ```
2. **D1 14:00**：写 `00_create_db.sql` 与 `01_schema.sql` 第一版。先建 11 张核心表，日志表、`password_hash`、`paid_at` 可当天补齐。
3. **D2 10:00**：让 B 能连库、让服务起得来——这是全组第一个里程碑，优先于任何 SQL 对象。

---

## 3. 你必须等待的点

| 时点 | 等谁 | 等什么（完成标志） | 等待期间做什么 | 超时处理 |
| --- | --- | --- | --- | --- |
| 开工 | 组长 | root 密码、允许建库建用户 | 读 13 号文档，列字段/约束清单 | 4 小时后升级组长，先用 SQLite 写 DDL 草稿 |
| T04 定稿前 | B | 确认 `password_hash`、`paid_at` 字段（技术默认已确认，若新增需提前 1 天） | 先按默认建表，保留兼容 | 1 天后按默认冻结，新增走变更 |
| T11 联调前 | B | 登录所需列与种子账号 | 先建列与账号，不必等接口 | 4 小时后先给最小可用账号 |
| T22 之前 | 自己 T04 冻结 | DDL 评审通过（B、E 各看一眼） | 写视图 SQL 草稿 | 当天未评审则默认通过，后续变更走变更单 |
| T43 之前 | E | 数据字典中文名、字段注释口径 | 先用 Workbench 逆向生成初稿 | 半天后按现有注释定稿 |
| 任何字段变更 | B / D | 变更理由、影响范围 | 评估影响并更新 `01_schema.sql` | 未经 A 同意不得改库 |

---

## 4. 你交付什么

| 交付物 | 接收方 | 时间 |
| --- | --- | --- |
| `00_create_db.sql`、`01_schema.sql`、`07_seed.sql` | B | D2 下班前 |
| 可读写数据库（T07 完成通知） | 全组 | D3 下班前 |
| `02_views.sql`、`05_functions.sql` | B/D | D4 下班前 |
| `03_triggers.sql`、`04_procedures.sql` | B/D | D5 下班前 |
| `06_events.sql`、`08_privileges.sql`、`09_demo_queries.sql` | E | D6 下班前 |
| ER 图 | E | D7 下班前 |

---

## 5. 自测与验收

- 所有 SQL 脚本可在空库**重复执行**（`DROP IF EXISTS` 或幂等判断）。
- `SHOW CREATE TABLE` 抽查：外键、生成列、唯一索引、CHECK 均存在。
- 业务回归：一本书借出→归还→再借第二次不报错；借阅证注销→重办成功；预约取消→再次预约成功。
- `pytest` 全绿（与 E 联合确认）。
- 权限验证：`lib_readonly` 执行 `INSERT` 必须失败。

---

## 6. 风险与注意

1. **最大坑**：`sqlite_where` 在 MySQL 上退化为普通 UNIQUE，历史借阅会触发 1062，必须用生成列。
2. **认证插件**：MySQL 8.0.35 默认 `caching_sha2_password`，PyMySQL 需安装 `cryptography`。
3. **`event_scheduler` 默认 OFF**：开启需 root；拿不到 root 时 T26 降级为应用内任务 + 管理端按钮，SQL 脚本保留用于报告。
4. **`ONLY_FULL_GROUP_BY` 默认开启**：视图和报表 SQL 的 `GROUP BY` 必须写全。
5. **逻辑删除 + 唯一键**：删除后学号/条码无法复用，需生成列方案。
6. **安全**：root 密码只进 `.env`（不入库），`.env` 加入 `.gitignore`。

---

## 7. 每日检查表

- [ ] 今天改动的 SQL 是否已提交并可在空库执行？
- [ ] 是否有字段变更未通知 B/D/E？
- [ ] 数据库是否仍可被 B 的服务连接？
- [ ] 是否有等待超过 4 小时的事项需要升级？
