# 测试计划（Test Plan）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/15-test-plan.md` |
| 版本 | v2（修订，待审查） |
| 日期 | 2026-10-02 |
| 上游文档 | `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/09-design-model.md`、`specs/14-api-spec.md` |
| 约束文档 | `specs/constitution.md` |

> 本计划覆盖核心用例（FR-001~FR-016 范围内）的成功路径与关键异常路径，遵循 NFR-002（业务规则内聚于领域层、可脱离 Web 单测）、NFR-004（事务与并发）、NFR-007（单元/集成/接口测试）与 NFR-012（可追溯）。删除类接口（FR-003/005/007/009）本迭代未实现，其测试待后续补充。

---

## 1. 测试策略

依据分层架构（Presentation → Application → Domain → Infrastructure，NFR-001）与详细设计 §2.2/§2.6，测试分两层：

- **单元测试（Unit）**：针对领域层与领域服务（纯逻辑），使用 mock 的 Repository，不依赖数据库与 Web 框架。覆盖额度/期限判定、罚款计算（含封顶）、预约 FIFO 队列、状态机、唯一键冲突、权限角色判定等（NFR-002、NFR-007）。
- **集成测试（Integration）**：跨层贯通 Controller → Application Service → Repository → SQLite（NFR-005），验证事务边界（BR-015）、HTTP 状态码与错误码、端到端流程、数据持久化与并发控制。

### 1.1 测试环境

| 项 | 说明 |
| --- | --- |
| 技术栈 | Python 3.10+、FastAPI、SQLAlchemy、SQLite（NFR-005，Q10 裁决） |
| 测试框架 | pytest |
| 单元测试 | mock `domain/repository/*` 接口，注入假数据 |
| 集成测试 | SQLAlchemy `sqlite:///:memory:`（或临时文件库），自动建表 + 种子数据 |
| 日期控制 | 系统日期经 `infrastructure/clock.py` 的 `Clock` 接口注入固定值，保证 `due_date`、逾期天数、保留期计算确定性（设计 §2.6） |
| 种子数据 | 读者、图书标题、副本、管理员（NFR-010），一键启动供演示与测试 |

### 1.2 判定依据

- 成功：`2xx` + 响应体字段符合各接口「响应结果」约定（14-api-spec §2）。
- 失败：`4xx`/`5xx` + 统一错误体 `{ code, message, details }`，`code` 取自错误码表（14-api-spec §1.3、09-design-model §2.5）。
- 权限：所有越权在应用服务层 `require_role` 判定（BR-016、NFR-003）。

---

## 2. 测试用例

> 每个用例含：测试编号、测试类型、关联（需求/用例/规则）、测试目标、前置条件、输入、操作步骤、预期结果。

---

### TC-001 注册读者成功

- **测试类型**：单元测试
- **关联**：FR-001 / UC-001 / BR-002、BR-016
- **测试目标**：验证读者注册成功路径，业务唯一键（`reader_no`）唯一性校验生效，生成有效读者。
- **前置条件**：`ReaderRepository` 中不存在 `reader_no="20260001"`（mock 返回 `None`）。
- **输入**：`reader_no="20260001"`, `name="张三"`, `reader_category=UNDERGRADUATE`, `contact="13800000000"`。
- **操作步骤**：
  1. 调用 `ReaderService.register(reader_no, name, reader_category, contact)`；
  2. 内部经 `ReaderFactory` 构造 `StudentReader`，校验 `reader_no` 唯一（mock `ReaderRepository.find_by_reader_no` 返回 `None`）；
  3. 持久化（mock `save`）。
- **预期结果**：返回 `Reader`，`reader_id > 0`，状态有效；未抛异常；可再次经 mock 查询命中该记录。

### TC-002 办理借阅证成功

- **测试类型**：单元测试
- **关联**：FR-002 / UC-002 / BR-001、BR-012、BR-016
- **测试目标**：验证系统管理员为已注册且无有效证的读者核发借阅证，生成唯一证号、状态 `ACTIVE`。
- **前置条件**：读者 `reader_id=1` 已注册；`BorrowCardRepository` 查得其无 `ACTIVE` 借阅证（mock 返回空）。
- **输入**：`operator_role=SYSTEM_ADMIN`, `operator_id=99`, `reader_id=1`。
- **操作步骤**：
  1. `require_role(SYSTEM_ADMIN)`；
  2. 加载 `Reader`，校验不存在 `ACTIVE` 证（BR-001 一对一）；
  3. 生成全局唯一 `card_no`，`BorrowCard.issue(card_no)` 置 `ACTIVE`；
  4. 持久化（mock `save`）。
- **预期结果**：返回 `card_no` 唯一、`status=ACTIVE`；`Reader.has_valid_card()` 为 `True`；不重复发证。

### TC-003 借阅证无效时借书失败

- **测试类型**：单元测试
- **关联**：FR-011 / UC-011 / BR-012、BR-016
- **测试目标**：验证读者借阅证非 `ACTIVE`（挂失/冻结/注销）时借书被拒。
- **前置条件**：读者持 `FROZEN` 借阅证；目标副本 `AVAILABLE`（mock 仓储返回对应实体）。
- **输入**：`borrow_book(operator_role=LIBRARIAN, operator_id=5, reader_id=1, barcode="B0001")`。
- **操作步骤**：调用 `CirculationService.borrow_book(...)`（内部 `LendingEligibility.check` 校验卡片可借）。
- **预期结果**：抛出 `CardNotActiveError` → HTTP `409 BUSINESS_RULE_VIOLATION`（`code: CARD_NOT_ACTIVE`）；不产生 `Loan`，副本状态不变。

### TC-004 借书成功

- **测试类型**：集成测试
- **关联**：FR-011 / UC-011 / BR-002、BR-006、BR-012、BR-015、BR-017
- **测试目标**：验证管理员代理读者借出 `AVAILABLE` 副本的完整成功路径与单事务（BR-015）。
- **前置条件**：本科生读者持 `ACTIVE` 证（在借 < 5）；副本 `barcode="B0001"` 状态 `AVAILABLE`；经办人 `LIBRARIAN`（`X-Librarian-Id`）；`Clock` 固定 `today=2026-10-01`。
- **输入**：`POST /api/v1/loans`，Header `X-Librarian-Id: 5`，Body `{ "reader_id": 1, "barcode": "B0001" }`。
- **操作步骤**：
  1. 发送请求；
  2. 系统校验角色/证有效/额度未超/无超期/副本 `AVAILABLE`；
  3. 创建 `Loan`（`due_date = 2026-10-01 + 30天 = 2026-10-31`），副本置 `BORROWED`（状态条件更新）；
  4. 单事务提交（BR-015）。
- **预期结果**：`201`；响应含 `loan_id`、`due_date="2026-10-31"`、`operator_id=5`；DB 中 `Loan` 存在、副本 `status=BORROWED`、读者在借数 +1。

### TC-005 超过借阅数量时借书失败

- **测试类型**：单元测试
- **关联**：FR-011 / BR-002
- **测试目标**：验证读者在借数已达分类额度上限时借书被拒。
- **前置条件**：本科生（上限 5）在借数 = 5（mock `LoanRepository` 返回 5 条 `ACTIVE` Loan）。
- **输入**：`borrow_book(operator_role=LIBRARIAN, reader_id=1, barcode="B0002")`。
- **操作步骤**：调用 `borrow_book`，`LendingEligibility.check` 校验额度。
- **预期结果**：抛出 `BorrowLimitExceeded` → HTTP `409 BUSINESS_RULE_VIOLATION`（`code: BORROW_LIMIT_EXCEEDED`，`details:{ current:5, limit:5 }`）；无新 `Loan`。

### TC-006 存在超期未还图书时借书失败

- **测试类型**：单元测试
- **关联**：FR-011 / BR-005
- **测试目标**：验证读者存在超期未还图书时禁止继续借书（未缴罚款不阻止借阅，但超期未还阻止）。
- **前置条件**：读者有一条 `ACTIVE` 且 `due_date < today` 的 Loan（mock 返回 `overdue`）。
- **输入**：`borrow_book(operator_role=LIBRARIAN, reader_id=1, barcode="B0002")`。
- **操作步骤**：调用 `borrow_book`，`LendingEligibility.check` 校验无超期未还。
- **预期结果**：抛出 `OverdueLoanExists` → HTTP `409 BUSINESS_RULE_VIOLATION`（`code: OVERDUE_LOAN_EXISTS`）；无新 `Loan`。

### TC-007 图书不可借时借书失败

- **测试类型**：单元测试
- **关联**：FR-011 / BR-006
- **测试目标**：验证目标副本非 `AVAILABLE`（已借出或不存在/已剔旧）时借书失败。
- **前置条件**：
  - 场景 A：副本 `barcode="B0002"` 状态 `BORROWED`；
  - 场景 B：`barcode="B9999"` 不存在（mock 返回 `None`）。
- **输入**：`borrow_book(operator_role=LIBRARIAN, reader_id=1, barcode=<对应条码>)`。
- **操作步骤**：分别调用 `borrow_book`。
- **预期结果**：
  - 场景 A：抛出 `ItemNotAvailable` → `409 BUSINESS_RULE_VIOLATION`（`code: ITEM_NOT_AVAILABLE`）；
  - 场景 B：抛出 `EntityNotFoundError` → `404 NOT_FOUND`；
  - 两场景均不产生 `Loan`、副本状态不变。

### TC-008 还书成功

- **测试类型**：集成测试
- **关联**：FR-012 / UC-012 / BR-012、BR-015、BR-017
- **测试目标**：验证管理员代理归还未超期副本的成功路径（无罚款、副本回馆）。
- **前置条件**：存在未归还 `Loan`（`loan_id=1001`，应还日期 ≥ 今日），副本 `BORROWED`；标题下无有效预约；经办人 `LIBRARIAN`；`Clock=today`。
- **输入**：`POST /api/v1/loans/1001/return`，Header `X-Librarian-Id: 5`，Body `{ "reader_id": 1 }`。
- **操作步骤**：
  1. 发送请求；
  2. 加载未归还 `Loan`（不存在/已归还则拒）；
  3. 记录 `returned_at=today`，逾期天数 ≤ 0 → 不生成罚款；
  4. 无预约 → 副本置 `AVAILABLE`；事务提交（BR-015）。
- **预期结果**：`200`；响应 `returned_at` 今日、`overdue_days=0`、`fine_amount=0`、`fine_status=null`、`item_disposition="AVAILABLE"`；DB 中 `Loan` 标记 `RETURNED`、副本 `AVAILABLE`。（借阅证挂失/冻结/注销亦允许归还，BR-012。）

### TC-009 归还非本馆藏书失败

- **测试类型**：集成测试
- **关联**：FR-012 / BR-006、BR-014 / UC-012 异常流
- **测试目标**：验证归还指向不存在的借阅记录或已归还的借阅记录时返回 404，系统状态不变。
- **前置条件**：`loan_id=1999` 对应的借阅记录不存在，或该 `Loan` 已 `status=RETURNED`。
- **输入**：`POST /api/v1/loans/1999/return`，Header `X-Librarian-Id: 5`，Body `{ "reader_id": 1 }`。
- **操作步骤**：发送还书请求。
- **预期结果**：HTTP `404 NOT_FOUND`（`"借阅记录不存在或已归还"`）；不产生罚款记录；副本状态与借贷状态均不变。

### TC-010 超期还书生成罚款

- **测试类型**：单元测试（纯领域逻辑；亦由 TC-008 的逾期变体在集成层覆盖）
- **关联**：FR-012 / FR-015 / BR-003、BR-004、BR-017
- **测试目标**：验证逾期归还触发罚款计算（日单价 × 逾期天数，封顶 50.00 元），生成 `UNPAID` 罚款。
- **前置条件**：
  - 场景 A：`Loan` 应还日 `today-10`，`item_type=CHINESE_BOOK`，`FineRule{daily_rate=0.20, cap=50.00}`；
  - 场景 B（封顶）：`Loan` 应还日 `today-200`，`item_type=THESIS`，`FineRule{daily_rate=0.50, cap=50.00}`（计算值 100.00 元）。
- **输入**：`FineCalculator.overdue_days(loan, today)` 与 `FineCalculator.calculate(loan, today, rule)`。
- **操作步骤**：
  1. `overdue_days = today - due_date`；
  2. `amount = daily_rate × overdue_days`，经 `rule.capped()` 应用封顶，保留两位小数。
- **预期结果**：
  - 场景 A：逾期 10 天，`amount = 0.20 × 10 = 2.00` 元，`FineRecord.status=UNPAID`；
  - 场景 B：计算值 100.00 元 > 封顶，取 `50.00` 元；
  - 未超期（`overdue_days ≤ 0`）时不生成罚款记录。

### TC-011 查询借阅信息成功

- **测试类型**：集成测试
- **关联**：FR-013 / UC-013 / BR-016
- **测试目标**：验证读者/管理员查询借阅记录列表（含在借、历史、逾期标记与关联罚款）。
- **前置条件**：读者 `reader_id=1` 存在若干 `Loan`（含在借与已归还）及关联 `FineRecord`；或不存在任何记录（空列表场景）。
- **输入**：
  - 场景 A（本人）：`GET /api/v1/readers/me/loans`，Header `X-User-Id: 1`；
  - 场景 B（管理员）：`GET /api/v1/loans?reader_id=1`，Header `X-Librarian-Id: 5`。
- **操作步骤**：发送查询请求，系统校验权限与数据归属（BR-016）后检索并映射。
- **预期结果**：`200`；`items` 含每条 `loan_id`、`due_date`、`is_overdue`、`fine_amount`、`fine_status`；无记录时返回空列表（成功，非错误）。

### TC-012 预约图书成功

- **测试类型**：集成测试
- **关联**：FR-014 / UC-014 / BR-008、BR-009、BR-011、BR-012
- **测试目标**：验证读者对无 `AVAILABLE` 副本的标题成功预约，进入 FIFO 队列。
- **前置条件**：读者持 `ACTIVE` 证；目标标题 `title_id=10` 下所有副本 `BORROWED`（无 `AVAILABLE`）；有效预约数 < 3；无重复有效预约。
- **输入**：`POST /api/v1/reservations`，Header `X-User-Id: 1`，Body `{ "title_id": 10 }`。
- **操作步骤**：
  1. 校验角色与数据归属（`reader_id == operator_id`）、证 `ACTIVE`（BR-012）；
  2. `ReservationQueue.enqueue` 校验无 `AVAILABLE` 副本（BR-008）、限额（BR-011）、无重复（Q6）；
  3. 创建 `WAITING` 预约按 `created_at` 入 FIFO；事务提交（BR-015）。
- **预期结果**：`201`；响应 `reservation_id`、`queue_position`（按 `created_at` 升序）、`status=WAITING`；DB 持久化，`title` 下未新增可借副本。

### TC-013 重复预约失败

- **测试类型**：单元测试
- **关联**：FR-014 / Q6、BR-008、BR-011
- **测试目标**：验证同一读者对同一标题的重复有效预约被拒（同时覆盖「存在可借副本」与「已达上限」两类拒绝）。
- **前置条件**：
  - 场景 A：读者已对该标题有 `WAITING` 预约（mock `ReservationRepository` 返回 1 条有效预约）；
  - 场景 B：标题下存在 `AVAILABLE` 副本；
  - 场景 C：读者有效预约数已达 3。
- **输入**：`create_reservation(operator_role=READER, reader_id=1, title_id=10)`。
- **操作步骤**：分别调用 `create_reservation`，触发 `ReservationQueue.enqueue` 校验。
- **预期结果**：
  - 场景 A：抛 `ReservationNotAllowed` → `409 BUSINESS_RULE_VIOLATION`（`code: RESERVATION_NOT_ALLOWED: DUPLICATE`，Q6）；
  - 场景 B：`code: ...AVAILABLE_EXISTS`（BR-008）；
  - 场景 C：`code: ...LIMIT_REACHED`（BR-011）；
  - 均不创建新预约。

### TC-014 普通读者不能执行管理员操作

- **测试类型**：集成测试（HTTP 层权限校验，BR-016、NFR-003）
- **测试目标**：验证 `READER` 角色被拒绝执行仅限 `LIBRARIAN`/`SYSTEM_ADMIN` 的操作，且不得越权访问他人数据。
- **前置条件**：普通读者 `reader_id=1`，请求头仅携带 `X-User-Id: 1`。
- **输入**：
  - a. `POST /api/v1/loans`（借书）→ `403`；
  - b. `POST /api/v1/cards`（办证）→ `403`；
  - c. `PUT /api/v1/policies/fine-rules`（维护规则）→ `403`；
  - d. `GET /api/v1/loans?reader_id=2`（查询他人）→ `403`。
- **操作步骤**：以 `X-User-Id` 头分别发起上述请求。
- **预期结果**：全部返回 `403 PERMISSION_DENIED`；系统状态不变，无任何越权写入或数据读取。同时验证多身份头冲突（`X-User-Id`+`X-Librarian-Id` 同携）返回 `400 VALIDATION_FAILED`（`code: AMBIGUOUS_IDENTITY`，14-api-spec §1.2）。

---

### TC-015 罚款独立查询与结算

- **测试类型**：集成测试
- **关联**：FR-015 / UC-015 / BR-003、BR-004、BR-013、BR-017
- **测试目标**：验证罚款的独立查询（列出未缴罚款）与独立结算（计算逾期罚款）接口的成功路径与权限/规则缺失异常。
- **前置条件**：读者 `reader_id=1` 存在若干 `UNPAID` `FineRecord`；`FineRule{daily_rate=0.20, cap=50.00}` 已配置（场景 A/B）；场景 C 中未配置任何 `FineRule`。
- **输入**：
  - 查询：`GET /api/v1/fines?reader_id=1&status=UNPAID`，Header `X-Librarian-Id: 5`；
  - 结算：`POST /api/v1/fines/calculate`，Header `X-Librarian-Id: 5`，Body `{ "loan_id": 1001 }`；
  - 权限场景：上述请求改携 `X-User-Id: 1`（READER）；
  - 规则缺失场景：结算时 `FineRule` 不存在。
- **操作步骤**：分别发送查询/结算请求，系统经 `FineService` 检索或计算并返回 `FineRecord`。
- **预期结果**：
  - 查询/结算成功：`200`；响应包含 `FineRecord`（查询返回列表、结算返回单条），字段含 `fine_amount`、`fine_status=UNPAID`；
  - 角色为 `READER` 时：返回 `403 PERMISSION_DENIED`；
  - 规则缺失时：返回 `500 RULE_NOT_CONFIGURED`，且事务回滚、不产生任何罚款记录。

---

### TC-016 并发借阅同一副本仅一个成功

- **测试类型**：集成测试（并发）
- **关联**：FR-011 / BR-015、NFR-004
- **测试目标**：验证两个读者并发借阅同一 `AVAILABLE` 副本时，仅一个成功，另一个因并发冲突失败，数据库保持一致性。
- **前置条件**：副本 `barcode="B0001"` 状态 `AVAILABLE`；读者 A（`reader_id=1`）、读者 B（`reader_id=2`）均持有效 `ACTIVE` 借阅证、在借数未达上限、无超期；`uq_loans_active_item` 唯一索引生效（BR-015）。
- **输入**：两个线程/协程同时发起 `POST /api/v1/loans`，Header 分别携 `X-Librarian-Id: 5`，Body 均为 `{ "reader_id": <A 或 B>, "barcode": "B0001" }`。
- **操作步骤**：并发启动两个借书请求，竞争同一副本；依赖单事务 + 条件状态更新 + 唯一索引保证互斥（BR-015、NFR-004）。
- **预期结果**：仅一个请求返回 `201`；另一个返回 `409 CONCURRENCY_CONFLICT`；DB 中该副本最多存在一条 `ACTIVE` `Loan`，副本状态保持 `BORROWED` 且归属唯一读者，无脏写。

---

### TC-017 到书分配（预约 FIFO 分配）

- **测试类型**：集成测试
- **关联**：UC-012 步骤 7 / BR-009、BR-010
- **测试目标**：验证归还副本时，按 FIFO 将副本分配给队首 `WAITING` 预约并置为可领取。
- **前置条件**：标题 `title_id=10` 下存在 2 名 `WAITING` 预约（读者 1、读者 2，按 `created_at` 升序）；某副本归还触发分配。
- **输入**：`POST /api/v1/loans/{loan_id}/return`（归还该标题下副本），Header `X-Librarian-Id: 5`。
- **操作步骤**：
  1. 归还副本（无超期则无罚款），因标题下有 `WAITING` 预约，不置 `AVAILABLE`；
  2. `ReservationQueue` 取队首预约（读者 1）置 `READY`；
  3. 副本置 `RESERVED`，`expire_at = ready_at + 3天`（BR-009 保留期 3 天）。
- **预期结果**：队首预约 `status=READY`、`ready_at` 已记录、`expire_at = ready_at + 3天`；副本 `item_disposition="RESERVED"`；读者 2 仍为 `WAITING`；不产生罚款。

---

### TC-018 保留期超时释放

- **测试类型**：集成测试
- **关联**：BR-010
- **测试目标**：验证预约处于 `READY` 且超过保留期（`expire_at < 今天`）时，自动取消并释放副本给队列下一位。
- **前置条件**：预约 `reservation_id=200` 状态 `READY` 且 `expire_at < 今天`；标题下还存在一位 `WAITING` 预约（读者 2）。
- **输入**：触发保留期到期处理（系统定时任务或归还/状态同步入口）。
- **操作步骤**：
  1. 检测 `READY` 且 `expire_at < today`；
  2. 预约置 `CANCELLED`（BR-010 超时释放，无惩罚）；
  3. 副本释放，若存在下一位 `WAITING` 则分配给读者 2（置 `READY`，重算 `expire_at = ready_at + 3天`），否则置 `AVAILABLE`。
- **预期结果**：该预约 `status=CANCELLED`；副本交给队列下一位（`READY`）或释放为 `AVAILABLE`；全过程不产生罚款记录。

---

## 3. 测试类型汇总

| 编号 | 测试用例 | 测试类型 | 主要验证点 |
| --- | --- | --- | --- |
| TC-001 | 注册读者成功 | 单元测试 | 唯一键校验、读者创建 |
| TC-002 | 办理借阅证成功 | 单元测试 | 一对一有效证、生成唯一证号 |
| TC-003 | 借阅证无效时借书失败 | 单元测试 | `CARD_NOT_ACTIVE` 校验 |
| TC-004 | 借书成功 | 集成测试 | 端到端借阅、单事务、期限计算 |
| TC-005 | 超过借阅数量时借书失败 | 单元测试 | 额度上限 `BORROW_LIMIT_EXCEEDED` |
| TC-006 | 存在超期未还图书时借书失败 | 单元测试 | 超期阻止 `OVERDUE_LOAN_EXISTS` |
| TC-007 | 图书不可借时借书失败 | 单元测试 | `ITEM_NOT_AVAILABLE` / 404 |
| TC-008 | 还书成功 | 集成测试 | 端到端归还、无罚款、副本回馆 |
| TC-009 | 归还非本馆藏书失败 | 集成测试 | 404（副本已剔除/记录不存在） |
| TC-010 | 超期还书生成罚款 | 单元测试 | 罚款计算、封顶、两位小数 |
| TC-011 | 查询借阅信息成功 | 集成测试 | 列表、逾期标记、空列表 |
| TC-012 | 预约图书成功 | 集成测试 | FIFO 入队、预约前置校验 |
| TC-013 | 重复预约失败 | 单元测试 | 重复/可借/限额拒绝 |
| TC-014 | 普通读者不能执行管理员操作 | 集成测试 | 角色与数据归属权限 |
| TC-015 | 罚款独立查询与结算 | 集成测试 | 罚款查询/结算、403、RULE_NOT_CONFIGURED 回滚 |
| TC-016 | 并发借阅同一副本仅一个成功 | 集成测试（并发） | 并发互斥 `CONCURRENCY_CONFLICT`、唯一索引 |
| TC-017 | 到书分配（预约 FIFO 分配） | 集成测试 | 队首 `READY`、副本 `RESERVED`、保留期 3 天 |
| TC-018 | 保留期超时释放 | 集成测试 | `READY` 超时→`CANCELLED`、释放给下一位 |

- **单元测试（8）**：TC-001、TC-002、TC-003、TC-005、TC-006、TC-007、TC-010、TC-013 —— 聚焦领域规则，mock Repository，无 DB/Web 依赖。
- **集成测试（10）**：TC-004、TC-008、TC-009、TC-011、TC-012、TC-014、TC-015、TC-016、TC-017、TC-018 —— 贯通分层 + SQLite，验证事务（BR-015）、HTTP 状态码、端到端流程与权限；其中 TC-016 为并发测试，TC-017/TC-018 为预约分配与保留期测试。
- 注：TC-010 的逾期罚款在 TC-008 的「逾期变体」集成场景中亦被覆盖（归还触发 `FineService`/UC-015，生成 `UNPAID` 罚款）。

---

## 4. 追溯矩阵（测试用例 → 需求 → 业务规则）

| 测试用例 | 需求 | 业务规则 |
| --- | --- | --- |
| TC-001 | FR-001 | BR-002、BR-016 |
| TC-002 | FR-002 | BR-001、BR-012、BR-016 |
| TC-003 | FR-011 | BR-012、BR-016 |
| TC-004 | FR-011 | BR-002、BR-006、BR-012、BR-015、BR-017 |
| TC-005 | FR-011 | BR-002 |
| TC-006 | FR-011 | BR-005 |
| TC-007 | FR-011 | BR-006 |
| TC-008 | FR-012 | BR-012、BR-015、BR-017 |
| TC-009 | FR-012 | BR-006、BR-014 |
| TC-010 | FR-012、FR-015 | BR-003、BR-004、BR-017 |
| TC-011 | FR-013 | BR-013、BR-014、BR-016 |
| TC-012 | FR-014 | BR-008、BR-009、BR-011、BR-012 |
| TC-013 | FR-014 | BR-008、BR-011、Q6 |
| TC-014 | FR-002、FR-011、FR-016 | BR-016 |
| TC-015 | FR-015 | BR-003、BR-004、BR-013、BR-017 |
| TC-016 | FR-011 | BR-015、NFR-004 |
| TC-017 | FR-014、UC-012 | BR-009、BR-010 |
| TC-018 | FR-014、UC-012 | BR-010 |

---

## 5. 后续补充

- 删除类接口（FR-003/005/007/009）本迭代未实现（14-api-spec §1「API 范围」），对应测试待后续迭代补充。
