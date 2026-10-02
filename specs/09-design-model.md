# 详细设计说明（Detailed Design）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/09-design-model.md` |
| 版本 | v1（新建，待审查） |
| 日期 | 2026-10-02 |
| 上游文档 | `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/05-domain-model.md`、`specs/07-architecture.md`、`specs/13-database-design.md` |
| 约束文档 | `specs/constitution.md` |
| 对应模型 | `specs/10-sequence-borrow-book.puml`、`specs/11-sequence-return-book.puml`、`specs/12-sequence-reserve-book.puml`（另行维护） |

> 本文件基于领域模型、架构与数据库设计为**代码实现**提供详细设计。设计单元为**用例**（与 `specs/03-use-cases.md` 的 UC-0XX 一一对应），逐项给出 Controller 入口、Application Service、Domain Service、Entity / Aggregate、Repository、DTO、异常与事务边界，并说明各类职责与设计模式落点。
>
> 技术栈（Q10 裁决）：**Python 3.10+ / FastAPI / SQLAlchemy / SQLite**（NFR-005）。分层与 MVC 映射遵循 `specs/07-architecture.md`；业务规则落点遵循 `constitution.md` 第 5 条（规则不得写在 Controller）。

---

## 1. 设计总览

### 1.1 分层与模块（源自架构 §1、§3）

```
Presentation  : api/routers/*（Controller + 入口） api/schemas/*（DTO）
Application   : application/*_service.py（用例编排 + 事务 + 权限校验）
Domain        : domain/model/*  domain/policy/*  domain/service/*  domain/repository/*
Infrastructure: infrastructure/repositories/*（Repository 实现） orm_models/*  mappers/*  db.py  seed.py
```

用例按业务主题归入七个模块（架构 §3）：

| 模块 | 路由前缀 | 应用服务 | 核心用例 |
| --- | --- | --- | --- |
| reader | `/readers` | `ReaderService` | UC-001 |
| card | `/cards` | `CardService` | UC-002、UC-003 |
| catalog | `/titles`、`/items` | `CatalogService` | UC-006、UC-007、UC-008、UC-009、UC-010 |
| circulation | `/loans` | `CirculationService` | UC-011、UC-012、UC-013 |
| reservation | `/reservations` | `ReservationService` | UC-014 |
| fine | `/fines` | `FineService` | UC-015 |
| admin | `/admins`、`/policies` | `AdminService`、`PolicyService` | UC-004、UC-005、UC-016 |

### 1.2 设计原则（源自领域模型 §1、架构 §7）

1. **规则内聚于领域层**：额度、期限、罚款、预约队列、状态机均实现于 Domain，可被脱离 Web 框架的单元测试直接调用（NFR-002）。
2. **Controller 不含业务判断**：仅做参数语法校验、鉴权入口、调用单一应用服务方法、序列化响应（constitution 第 5 条）。
3. **一个应用服务方法 = 一个事务**（Unit of Work）。事务在应用服务层开启与提交，领域层不感知事务（架构 §6）。
4. **Repository 接口在领域层定义、基础设施层实现**，隔离 ORM 与领域模型（NFR-005）。

---

## 2. 通用设计要素

### 2.1 Controller 入口约定

- 每个 Controller 是一个 FastAPI `APIRouter`（或其中一组处理函数），仅负责：解析身份（`librarian_id` / `admin_id` / `user_id`）→ 语法校验 DTO → 调用**单一**应用服务方法 → 序列化响应 → 捕获 `PermissionDeniedError` 等统一异常。
- 不含任何业务规则判定、SQL 或 Repository 调用（constitution 第 5 条）。
- 跨模块协作（如还书触发罚款、到书分配）发生在**应用服务层**，Controller 之间不直接互相调用。

### 2.2 Application Service 约定

- 方法粒度：一个方法对应一个用例的一个完整业务动作（如 `CirculationService.borrow_book(...)`）。
- 方法签名统一携带 `operator_id` 与 `operator_role`（权限校验依据，BR-016、G21）。
- 职责顺序：`require_role(...)` → 加载聚合/实体（经 Repository）→ 调用领域对象/领域服务 → 持久化（Repository.save）→ 提交事务 → 组装 DTO。

### 2.3 Repository 接口约定（领域层定义）

所有 Repository 在 `domain/repository/` 定义抽象接口，返回**领域实体**（非 ORM 模型）。通用方法：

- `get_by_id(id) -> Entity | None`（逻辑删除的实体视为不存在，由实现层附加 `deleted = 0`）
- `find_by_*(...) -> list[Entity]`（按业务键检索）
- `save(entity)` / `add(entity)`（持久化或新增）
- `exists*(...) -> bool`（唯一性/在途业务判定辅助）

实现层（`infrastructure/repositories/`）用 SQLAlchemy 完成 ORM 映射与会话管理；读写均经 `mappers/` 在 ORM 模型与领域实体间转换。

### 2.4 DTO 约定

- 请求 DTO（Pydantic `BaseModel`，位于 `api/schemas/`）：仅承载入参语法校验（必填、类型、枚举取值、格式），不含业务规则。
- 响应 DTO：领域实体经应用服务映射后的扁平结构，禁止直接把 ORM 模型或领域实体作为出入参（NFR-001、DTO 隔离）。
- 统一错误响应体：`{ "code": "...", "message": "...", "details": {...} }`。

### 2.5 异常约定（架构 §5）

| 异常 | 定义层 | HTTP | 错误码 |
| --- | --- | --- | --- |
| `ValidationError` | Domain | 400 | `VALIDATION_FAILED` |
| `PermissionDeniedError` | Application | 403 | `PERMISSION_DENIED` |
| `EntityNotFoundError` | Domain | 404 | `NOT_FOUND` |
| `BusinessRuleViolation`（及其子类） | Domain | 409 | `BUSINESS_RULE_VIOLATION` |
| `ConcurrencyConflictError` | Domain | 409 | `CONCURRENCY_CONFLICT` |
| `ConfigurationError` | Domain | 500 | `RULE_NOT_CONFIGURED` |

领域层只**抛出**异常、不捕获、不转 HTTP；Application Service 负责事务回滚；Presentation 由统一异常处理器映射 HTTP 状态。

### 2.6 事务与并发（架构 §6、数据库设计 §6）

- 应用服务方法开启 SQLAlchemy Session 事务，整段逻辑成功才提交，任一步失败整体回滚。
- 借书、还书（含罚款生成与预约分配）必须事务保证（BR-015）。
- 并发控制：同一 `LibraryItem` 借出使用**状态条件更新**（`UPDATE ... WHERE status = 'AVAILABLE'`）+ 部分唯一索引 `uq_loans_active_item` 双重保障，仅一个请求成功，另一个抛 `ConcurrencyConflictError`（BR-015、NFR-004）。
- 系统日期由 `infrastructure/clock.py` 提供的 `Clock` 接口给出；测试时可注入固定日期，保证借阅期限、逾期天数与保留期计算的确定性。

---

## 3. 用例详细设计（以用例为基本单元）

> 每个用例按固定结构展开：入口（Controller）/ Application Service / Domain Service / Entity·Aggregate / Repository / DTO / 异常 / 事务边界 / 处理流程。

### 3.1 UC-011 办理借书 ★

- **入口**：`circulation.py` → `POST /loans`（`CirculationController.borrow_book`）
- **Application Service**：`CirculationService.borrow_book(operator_id, operator_role, reader_id, barcode)`
- **Domain Service**：`LendingEligibility.check(reader, card, loans, policy, today)`
- **Entity / Aggregate**：
  - `Reader`（被代理读者，提供 `category`、`current_loan_count`）
  - `BorrowCard`（状态校验，`is_borrowable()`）
  - `LibraryItem`（副本状态机，`is_available()` / `mark_borrowed()`）
  - `Loan`（聚合根，`create(reader, item, policy, today)` 计算 `due_date`）
  - `BorrowPolicy`（策略对象，提供册数上限与期限，BR-002）
- **Repository**：`ReaderRepository`、`BorrowCardRepository`、`LibraryItemRepository`、`LoanRepository`、`BorrowPolicyRepository`
- **DTO**：
  - 请求：`BorrowRequest{reader_id: int, barcode: str}` + 头部 `librarian_id`/`admin_id`
  - 响应：`LoanView{loan_id, due_date, item_barcode, operator_id}`
- **异常**：`PermissionDeniedError`（角色非 LIBRARIAN/SYSTEM_ADMIN、未指定被代理读者）、`EntityNotFoundError`（读者/副本不存在）、`CardNotActiveError`（借阅证非 ACTIVE）、`BorrowLimitExceeded`（达额度上限）、`OverdueLoanExists`（存在超期未还）、`ItemNotAvailable`（副本非 AVAILABLE）、`ConcurrencyConflictError`（并发借出同一副本）
- **事务边界**：单事务。范围 = 校验资格 → 创建 `Loan`（含 `due_date`）→ 副本置 `BORROWED`（状态条件更新）→ 保存。任一步失败回滚，借阅记录与副本状态均不变（BR-015）。
- **处理流程**（依据 UC-011 基本事件流）：
  1. Controller 解析 `operator_id/role`，语法校验请求；
  2. Application `require_role(LIBRARIAN, SYSTEM_ADMIN)`；未指定 `reader_id` → `PermissionDeniedError`；
  3. 加载 `Reader`、`BorrowCard`、`LibraryItem`、该读者 `Loan` 列表、`BorrowPolicy`；
  4. `LendingEligibility.check(...)`：依次校验 卡片可借 → 额度未超 → 无超期未还；不通过抛对应 `BusinessRuleViolation` 子类；
  5. `Loan.create(reader, item, policy, today, operator_id, operator_role)` 生成 `due_date = today + policy.loan_days`，并写入经办人信息；
  6. `item.mark_borrowed()`（状态条件更新，影响行数为 0 抛 `ConcurrencyConflictError`）；
  7. 提交事务，组装 `LoanView` 返回。

### 3.2 UC-012 办理还书 ★

- **入口**：`circulation.py` → `POST /loans/{loan_id}/return`（`CirculationController.return_book`）
- **Application Service**：`CirculationService.return_book(operator_id, operator_role, reader_id, loan_id)`
- **Domain Service**：`FineCalculator`（逾期天数与罚款金额，UC-012 步骤 6 内联触发 UC-015）、`ReservationQueue`（到书分配，extend）
- **Entity / Aggregate**：
  - `Loan`（标记 `returned_at`、`status=RETURNED`；`overdue_days(return_date)`）
  - `LibraryItem`（状态流转至 `AVAILABLE` 或 `RESERVED`）
  - `BookTitle`（聚合根，提供 `next_reservation()` 与 `has_available_item()` 判定）
  - `Reservation`（置 `READY` 并设 3 天保留期，BR-010）
  - `FineRecord`（聚合根，生成 `UNPAID` 罚款）
  - `FineRule`（策略对象，按 `ItemType` 取日单价与封顶，BR-003、BR-004）
- **Repository**：`LoanRepository`、`LibraryItemRepository`、`BookTitleRepository`、`ReservationRepository`、`FineRecordRepository`、`FineRuleRepository`
- **DTO**：
  - 请求：`ReturnRequest{reader_id: int, loan_id: int}`
  - 响应：`ReturnView{returned_at, overdue_days, fine_amount, fine_status, item_disposition}`（`AVAILABLE` / `RESERVED_TO:<reader_id>`）
- **异常**：`PermissionDeniedError`（READER 发起 / 未指定读者）、`EntityNotFoundError`（借阅记录不存在）、`BusinessRuleViolation`（`Loan` 已 `RETURNED` → 重复归还）、`ConfigurationError`（`FineRule` 未配置该类型，触发时事务回滚）
- **事务边界**：单事务。范围 = 记录归还日期 → 计算逾期并生成 `FineRecord` → 副本置 `RESERVED`（有预约）或 `AVAILABLE` → 预约置 `READY` 并设保留期 → 保存。与 UC-015 同生共死，罚款为孤立记录时整体回滚（BR-013、BR-015）。
- **处理流程**（依据 UC-012 基本事件流）：
  1. Controller 解析身份、语法校验；
  2. Application `require_role(LIBRARIAN, SYSTEM_ADMIN)`；
  3. 加载未归还 `Loan`（不存在或已归还 → 拒绝）；借阅证挂失/冻结/注销仍允许归还（BR-012）；
  4. `loan.return_item(today, operator)` 置归还日期与状态；
  5. 计算 `overdue_days = loan.overdue_days(today)`；若 > 0 调用 `FineCalculator.calculate(loan, today, rule)` 生成 `UNPAID` `FineRecord`；
  6. 判断 `BookTitle` 是否存在有效预约：`ReservationQueue.allocate(item, now)` 将副本置 `RESERVED`、队首预约置 `READY`、置 `expire_at = ready_at + 3天`；否则 `item.mark_available()`；
  7. 提交事务，返回 `ReturnView`。

### 3.3 UC-014 预约图书 ★

- **入口**：`reservation.py` → `POST /reservations`（`ReservationController.create_reservation`）
- **Application Service**：`ReservationService.create_reservation(operator_id, operator_role, reader_id, title_id)`
- **Domain Service**：`ReservationQueue.enqueue(title, reader, now)`
- **Entity / Aggregate**：
  - `Reader`（借阅证状态、`has_valid_card()`）
  - `BorrowCard`（`is_borrowable()` 仅 ACTIVE 可预约，BR-012）
  - `BookTitle`（聚合根，`has_available_item()` 判定预约前提，BR-008）
  - `Reservation`（实体，FIFO 位次、保留期、`mark_ready` / `cancel` / `fulfill`）
- **Repository**：`ReaderRepository`、`BorrowCardRepository`、`BookTitleRepository`、`ReservationRepository`
- **DTO**：
  - 请求：`ReserveRequest{title_id: int}`（读者本人时 `reader_id` 取自身；管理员代发起时显式传 `reader_id`）
  - 响应：`ReservationView{reservation_id, queue_position, status}`
- **异常**：`PermissionDeniedError`（读者越权操作他人预约、角色不符）、`BusinessRuleViolation`（`ReservationNotAllowed`：存在 `AVAILABLE` 副本 / 已达上限 3 / 重复有效预约，BR-008、BR-011、Q6）、`CardNotActiveError`（借阅证非 ACTIVE）、`EntityNotFoundError`（标题不存在）
- **事务边界**：单事务。范围 = 校验前置条件 → 创建 `Reservation` 入 FIFO 队列 → 保存。队列排序与状态变更在同一 `BookTitle` 聚合事务内（BR-009、BR-015）。
- **处理流程**（依据 UC-014 基本事件流）：
  1. Controller 解析身份；读者只能为本人预约；
  2. Application `require_role(READER, LIBRARIAN, SYSTEM_ADMIN)`，并对 `READER` 校验 `reader_id == operator_id`；
  3. 加载 `Reader`、`BorrowCard`、`BookTitle`、`Reservation` 列表；
  4. `BorrowCard.is_borrowable()` 校验（BR-012）；
  5. `ReservationQueue.enqueue(...)` 内部校验：标题下无 `AVAILABLE` 副本（BR-008）、有效预约数 < 3（BR-011）、无重复有效预约（Q6），否则抛 `ReservationNotAllowed`；
  6. 创建 `Reservation`（`WAITING`，`created_at` 为队列序号），提交事务，返回队列位次。
- **关联**：到书分配与保留期超时释放由 UC-012（步骤 7）与定时/查询触发的 `ReservationQueue.allocate` / `release_expired` 完成，释放给队列下一位（BR-010）。

### 3.4 UC-013 查询借阅信息

- **入口**：`circulation.py` → `GET /loans?reader_id=...`（或 `GET /readers/me/loans`）（`CirculationController.list_loans`）
- **Application Service**：`CirculationService.list_loans(operator_id, operator_role, reader_id)`
- **Domain Service**：无（纯读取 + 视图映射；逾期状态由 `Loan.is_overdue(today)` 计算）
- **Entity / Aggregate**：
  - `Reader`（数据归属主体，`reader_id`）
  - `Loan`（聚合根，承载借出/应还/归还日期、`is_overdue`、关联 `item_id`）
  - `FineRecord`（聚合根，关联罚款金额与状态，经 `loan_id` 关联）
- **Repository**：`ReaderRepository`、`LoanRepository`、`FineRecordRepository`（按 `reader_id`/`loan_id` 检索）
- **DTO**：
  - 请求：路径/查询参数 `reader_id`（读者本人省略，取 `operator_id`）
  - 响应：`LoanListView{items: [LoanView{loan_id, item_barcode, borrowed_at, due_date, returned_at, is_overdue, fine_amount, fine_status}]}`
- **异常**：`PermissionDeniedError`（读者查询他人）、`EntityNotFoundError`（读者不存在）
- **事务边界**：**无写事务**（只读）。可置于只读 Session/自动提交。
- **处理流程**：
  1. Controller 解析身份；
  2. Application `require_role(READER, LIBRARIAN, SYSTEM_ADMIN)`；`READER` 角色强制 `reader_id == operator_id`（BR-016）；
  3. 加载该读者全部 `Loan`（含历史与在借）及关联 `FineRecord`；
  4. 计算每条记录的 `is_overdue(today)` 与罚款信息，映射为 `LoanListView` 返回；无记录返回空列表（成功，非错误）。

### 3.5 UC-002 办理借阅证

- **入口**：`card.py` → `POST /cards`（`CardController.issue_card`）
- **Application Service**：`CardService.issue_card(operator_id, operator_role, reader_id)`
- **Domain Service**：无（校验可由 `BorrowCard` 自身状态不变量 + `BorrowCardRepository` 唯一索引完成）
- **Entity / Aggregate**：
  - `Reader`（被核发读者；`has_valid_card()`）
  - `BorrowCard`（实体，聚合根候选；`issue(card_no)` 置 `ACTIVE`，BR-001、BR-012）
- **Repository**：`ReaderRepository`、`BorrowCardRepository`
- **DTO**：
  - 请求：`IssueCardRequest{reader_id: int}`
  - 响应：`CardView{card_no, status, issued_at}`
- **异常**：`PermissionDeniedError`（角色非 SYSTEM_ADMIN）、`EntityNotFoundError`（读者不存在/已删除）、`BusinessRuleViolation`（读者已持有效借阅证，`uq_cards_active_reader` 部分唯一索引兜底，BR-001）
- **事务边界**：单事务。范围 = 校验读者与唯一有效证 → 生成唯一 `card_no` → 创建 `BorrowCard(ACTIVE)` → 保存。
- **处理流程**（依据 UC-002 基本事件流）：
  1. Controller 解析 `admin_id`、`require_role(SYSTEM_ADMIN)`；
  2. 加载 `Reader`；校验其不存在状态为 `ACTIVE` 的 `BorrowCard`（BR-001 一对一）；
  3. 生成全局唯一 `card_no`，`BorrowCard.issue(card_no)` 置 `ACTIVE`；
  4. 提交事务，返回 `CardView`。注：注销后同一读者可重新核发新证（UC-002 备选流 2a，仅限无在途业务）。

### 3.6 UC-006 添加图书标题信息

- **入口**：`catalog.py` → `POST /titles`（`CatalogController.create_title`）
- **Application Service**：`CatalogService.create_title(operator_id, operator_role, payload)`
- **Domain Service**：无
- **Entity / Aggregate**：`BookTitle`（聚合根，承载编目信息；`item_type` 决定罚款规则取值）
- **Repository**：`BookTitleRepository`
- **DTO**：
  - 请求：`CreateTitleRequest{title, authors, isbn?, publisher?, category_code?, item_type: ItemType}`
  - 响应：`TitleView{title_id, title, item_type, status}`
- **异常**：`PermissionDeniedError`（角色非 LIBRARIAN/SYSTEM_ADMIN）、`ValidationError`（必填缺失、`item_type` 不在枚举、ISBN 格式非法）
- **事务边界**：单事务（仅创建，无跨实体写）。
- **处理流程**：
  1. Controller 语法校验 DTO（`item_type` 取值、必填项）；
  2. Application `require_role(LIBRARIAN, SYSTEM_ADMIN)`；
  3. `BookTitle` 工厂（经 `LibraryItemFactory` 仅用于副本，此处用 `BookTitle` 构造）创建标题，`deleted=0`；论文类型允许导师/授予单位为空（C10）；
  4. `BookTitleRepository.save(...)`，返回 `TitleView`。

### 3.7 UC-008 添加馆藏副本

- **入口**：`catalog.py` → `POST /titles/{title_id}/items`（`CatalogController.add_item`）
- **Application Service**：`CatalogService.add_item(operator_id, operator_role, title_id, payload)`
- **Domain Service**：无（使用 `LibraryItemFactory` 创建正确子类实例）
- **Entity / Aggregate**：
  - `BookTitle`（归属主体，`title_id`）
  - `LibraryItem`（抽象基类）及其子类 `Book` / `Magazine` / `Thesis`（经 `LibraryItemFactory` 按 `ItemType` 实例化；`mark` 初始 `AVAILABLE`）
- **Repository**：`BookTitleRepository`、`LibraryItemRepository`
- **DTO**：
  - 请求：`AddItemRequest{barcode: str, location: str, item_type: ItemType, language?, edition?, issue_no?, advisor?, awarding_unit?, degree?}`
  - 响应：`ItemView{item_id, barcode, status, title_id}`
- **异常**：`PermissionDeniedError`（角色非 LIBRARIAN/SYSTEM_ADMIN）、`EntityNotFoundError`（标题不存在/已删除）、`ValidationError`（`barcode` 重复、必填缺失、`language` 与 `item_type` 不一致）
- **事务边界**：单事务。范围 = 校验标题存在 → 校验 `barcode` 唯一（`uq_items_barcode`）→ 创建 `LibraryItem(AVAILABLE)` → 保存。
- **处理流程**：
  1. Controller 语法校验；
  2. Application `require_role(LIBRARIAN, SYSTEM_ADMIN)`；加载 `BookTitle`（不存在/已删除 → 拒绝）；
  3. 校验 `barcode` 全局唯一；
  4. `LibraryItemFactory.create(item_type, barcode, location, ...)` 构造 `Book`/`Magazine`/`Thesis`，初始 `status=AVAILABLE`；
  5. `LibraryItemRepository.save(...)`，返回 `ItemView`。

### 3.8 UC-015 计算超期罚款 ★

- **入口（独立启动）**：`fine.py` → `POST /fines/calculate` 或 `GET /fines?reader_id=...`（查询/手动结算）（`FineController.calculate` / `FineController.list`）
- **Application Service**：`FineService.calculate(operator_id, operator_role, reader_id | loan_id)` / `FineService.list_unpaid(operator_id, operator_role, reader_id)`
- **Domain Service**：`FineCalculator.overdue_days(loan, return_date)`、`FineCalculator.calculate(loan, return_date, rule) -> Money | None`、`FineCalculator.calculate_for_reader(loans, rules)`
- **Entity / Aggregate**：
  - `Loan`（聚合根，提供 `overdue_days` 与 `due_date`）
  - `FineRecord`（聚合根，承载 `UNPAID` 罚款，`create(loan, rule, calculator)`）
  - `FineRule`（策略对象，按 `ItemType` 取 `daily_rate` 与 `cap`，BR-003、BR-004）
  - `LibraryItem` / `BookTitle`（提供 `ItemType` 用于取规则）
- **Repository**：`LoanRepository`、`FineRecordRepository`、`FineRuleRepository`、`LibraryItemRepository`（或经 `BookTitle` 取 `item_type`）
- **DTO**：
  - 请求：`CalculateFineRequest{reader_id? | loan_id?}`（或由 UC-012 内部驱动，不经 Controller）
  - 响应：`FineView{fine_id?, loan_id, item_type, overdue_days, daily_rate, amount, status}`（无罚款时 `amount=0` / 空结果）
- **异常**：`PermissionDeniedError`（独立启动时角色为 READER）、`ValidationError`（标识缺失/无效）、`ConfigurationError`（`FineRule` 未配置该 `ItemType`，中止罚款生成，BR-015 触发时事务回滚）
- **事务边界**：
  - 由 UC-012 触发：无独立事务，复用还书事务（BR-015）；
  - 独立启动：单事务（仅当实际产生罚款时写 `FineRecord`；无逾期则不写、不抛错）。
- **处理流程**（依据 UC-015 基本事件流）：
  1. 独立启动路径：Controller 解析 `librarian_id`/`admin_id`，`require_role(LIBRARIAN, SYSTEM_ADMIN)`；
  2. 加载 `Loan`（或其集合）、关联 `LibraryItem`/`BookTitle` 的 `ItemType`、`FineRule`；
  3. `FineCalculator.overdue_days(loan, today)` 计算自然日逾期天数；`<= 0` → 无罚款、返回空/0 结果；
  4. `rule = FineRuleRepository.by_item_type(item_type)`；缺失 → `ConfigurationError`；
  5. `FineCalculator.calculate(...)` 金额 = `daily_rate × overdue_days`，经 `rule.capped()` 应用 50.00 元封顶，保留两位小数；
  6. 创建 `FineRecord(UNPAID)`，提交事务（独立场景）或随还书事务提交（内部场景）。

---

## 4. 各类职责说明

### 4.1 表现层 / Controller

| 类 | 职责 |
| --- | --- |
| `CirculationController` | 借书、还书、借阅查询的 HTTP 入口；解析 `librarian_id`/`admin_id`/`user_id`，语法校验 DTO，调用 `CirculationService`，序列化响应 |
| `CatalogController` | 图书标题与馆藏副本增删查的 HTTP 入口 |
| `CardController` | 借阅证办理/注销 HTTP 入口 |
| `ReservationController` | 预约创建 HTTP 入口 |
| `FineController` | 罚款计算/查询 HTTP 入口 |
| `ReaderController` / `AdminController` | 读者注册、管理员账号与规则维护入口 |

### 4.2 应用服务层（Application Service）

| 类 | 职责 |
| --- | --- |
| `CirculationService` | 编排 UC-011/012/013：事务边界、权限校验、加载聚合、调用领域服务、持久化、组装 DTO |
| `CatalogService` | 编排 UC-006/007/008/009/010：标题与副本的增删查，工厂创建 `LibraryItem` 子类 |
| `CardService` | 编排 UC-002/003：借阅证的办理与注销（含在途业务校验） |
| `ReservationService` | 编排 UC-014：预约创建，调用 `ReservationQueue` |
| `FineService` | 编排 UC-015：罚款计算与查询，调用 `FineCalculator` |
| `ReaderService` | 编排 UC-001：读者注册与唯一键校验 |
| `AdminService` | 编排 UC-004/005：管理员账号增删（逻辑删除） |
| `PolicyService` | 编排 UC-016：借阅/罚款规则维护，参数合法性校验 |

### 4.3 领域实体与聚合根（Domain Entity / Aggregate）

| 类 | 构造型 | 职责 |
| --- | --- | --- |
| `Reader`（抽象） | 实体 | 读者身份与分类；`current_loan_count`、`has_overdue`、`has_valid_card` 等行为入口 |
| `StudentReader` / `TeacherReader` | 实体 | `Reader` 子类，约束 `ReaderCategory` 取值 |
| `BorrowCard` | 实体 | 借阅证状态机（ACTIVE/LOST/FROZEN/CANCELLED）、`is_borrowable()`/`is_returnable()` |
| `BookTitle` | 聚合根 | 编目信息；`has_available_item()`、`next_reservation()`、副本与预约集合管理 |
| `LibraryItem`（抽象） | 实体 | 副本状态机（AVAILABLE/BORROWED/RESERVED/UNAVAILABLE）、`is_available()`/`mark_*()` |
| `Book` / `Magazine` / `Thesis` | 实体 | `LibraryItem` 子类，`item_type()` 由子类给出，供罚款规则取值 |
| `Loan` | 聚合根 | 借阅记录；`due_date` 计算、`overdue_days()`、`return_item()`；永久保留 |
| `Reservation` | 实体 | 预约记录；FIFO 位次、保留期、`mark_ready`/`cancel`/`fulfill` |
| `FineRecord` | 聚合根 | 罚款记录；金额与 `UNPAID` 状态，关联 `Loan` 与 `Reader` |
| `Librarian` / `SystemAdmin` | 实体 | 经办人身份与角色值，用于权限校验；逻辑删除保留历史 |

### 4.4 策略对象（Policy）

| 类 | 职责 |
| --- | --- |
| `BorrowPolicy` | 按 `ReaderCategory` 给出册数上限与期限（BR-002）；`due_date_from`、`within_limit` |
| `FineRule` | 按 `ItemType` 给出日罚金与封顶值（BR-003、BR-004）；`capped(amount)` |

### 4.5 领域服务（Domain Service）

| 类 | 职责 |
| --- | --- |
| `LendingEligibility` | 集中校验借书三项前置：借阅证可借 → 额度未超 → 无超期未还（BR-002、BR-005、BR-012） |
| `FineCalculator` | 纯函数式计算逾期天数与罚款金额（含封顶、两位小数），无副作用、可单测（BR-017） |
| `ReservationQueue` | 维护某标题下预约 FIFO 排序、到书分配、保留期超时释放（BR-009、BR-010） |

### 4.6 仓储（Repository，领域定义 / 基础设施实现）

| 接口 | 职责 |
| --- | --- |
| `ReaderRepository` | 读者增查、按 `reader_no` 唯一性校验 |
| `BorrowCardRepository` | 借阅证增查、按读者查有效证 |
| `BookTitleRepository` | 标题增查、按条件检索、逻辑删除过滤 |
| `LibraryItemRepository` | 副本增查、按 `barcode` 唯一性、按 `title_id+status` 判定可借 |
| `LoanRepository` | 借阅记录增查、按读者查在借/超期、部分唯一索引保证单副本在借 |
| `ReservationRepository` | 预约增查、按 `title_id+status+created_at` 取队首、统计有效数 |
| `FineRecordRepository` | 罚款增查、按读者/借阅记录查未缴 |
| `BorrowPolicyRepository` / `FineRuleRepository` | 规则增查，按分类/类型匹配 |

### 4.7 工厂与值对象

| 类 | 职责 |
| --- | --- |
| `ReaderFactory` | 按 `ReaderCategory` 构造 `StudentReader` / `TeacherReader`（STI 判别列 → 子类） |
| `LibraryItemFactory` | 按 `ItemType` 构造 `Book` / `Magazine` / `Thesis` |
| `Money` / `Barcode` / `ISBN` / `ReaderNumber` / `BorrowPeriod` | 值对象，消除基本类型偏执，保证金额（分）与标识语义 |

---

## 5. 设计模式使用位置

| 模式 | 应用位置 | 解决的问题 |
| --- | --- | --- |
| **Service Layer（服务层）** | `CirculationService` / `CatalogService` / `CardService` / `ReservationService` / `FineService` 等 | 组织用例流程、界定事务边界、集中权限校验；避免用例逻辑泄漏到 Controller 或实体 |
| **Domain Service（领域服务）** | `LendingEligibility`、`FineCalculator`、`ReservationQueue` | 承载跨实体业务规则（额度校验、罚款计算、预约队列），从实体中抽离以满足可测试性（NFR-002）并避免实体膨胀 |
| **Strategy（策略）** | `BorrowPolicy`（按读者分类）、`FineRule`（按借出物类型） | 易变规则参数与算法从实体分离；新增分类/类型仅增策略实例，不改流程（BR-002、BR-003、FR-016） |
| **Factory（工厂）** | `ReaderFactory`、`LibraryItemFactory` | 封装「判别列 → 子类」构造逻辑，保证子类与分类枚举一致；读取时由 Mapper 经工厂重建正确子类（STI 映射，数据库设计 §7） |
| **Repository（仓储）** | 9 个 `*Repository` 接口 + 基础设施实现 | 领域层只依赖抽象；持久化实现可替换；隔离 ORM 与领域模型（NFR-005） |
| **DTO（数据传输对象）** | `api/schemas/*`（Pydantic）、`application/dto/*` | 隔离接口层与领域层，避免 ORM/实体直接暴露；请求校验与响应序列化独立演进 |
| **MVC** | Controller = FastAPI 路由；Model = Domain + Application；View = 响应 DTO | 分离界面、控制与模型，Controller 不含业务判断（NFR-001） |
| **State（状态机，辅助）** | `LibraryItem`、`BorrowCard`、`Reservation`、`FineRecord` 的 `status` 字段与方法 | 状态转换约束封装在实体内，避免外部随意赋值 |
| **Value Object（值对象，辅助）** | `Money`、`Barcode`、`ISBN`、`ReaderNumber`、`BorrowPeriod` | 保证金额、标识与期限的语义与不变量 |
| **Dependency Injection（依赖注入，辅助）** | FastAPI `Depends` 注入服务与 Repository | 降低耦合，便于测试替换实现 |
| **Single Table Inheritance（STI，映射策略）** | `readers`（`reader_category` 判别）、`library_items`（`item_type` 判别） | 继承层次映射到单表，高频查询无需 JOIN（BR-008、BR-003）；与 Factory/Strategy 配合 |

---

## 6. 关键协作序列（摘要）

- **借书（UC-011）**：Controller → `CirculationService.borrow_book`（事务）→ `require_role` → 加载 `Reader`/`BorrowCard`/`LibraryItem`/`Loan`/`BorrowPolicy` → `LendingEligibility.check` → `Loan.create` → `item.mark_borrowed`（状态条件更新）→ 保存 → 提交。
- **还书（UC-012）**：Controller → `CirculationService.return_book`（事务）→ `Loan.return_item` → `FineCalculator.calculate`（>0 生成 `FineRecord`）→ `ReservationQueue.allocate`/`item.mark_available` → 保存 → 提交。
- **预约（UC-014）**：Controller → `ReservationService.create_reservation` → `require_role` + 数据归属校验 → `ReservationQueue.enqueue`（BR-008/011/Q6）→ 保存 → 提交。
- **罚款（UC-015 独立）**：Controller → `FineService.calculate`（事务）→ `FineCalculator.overdue_days` → `FineRule` 取价 → `calculate` + `capped` → 生成 `FineRecord` → 提交。

---

## 7. 追溯矩阵（用例 → 设计要素 → 业务规则）

| 用例 | Application Service | 关键 Domain 元素 | 关键 Repository | 关键异常 | 事务 |
| --- | --- | --- | --- | --- | --- |
| UC-011 办理借书 | `CirculationService` | `LendingEligibility`、`Loan`、`LibraryItem`、`BorrowPolicy` | Reader/Card/Item/Loan/Policy | `CardNotActiveError`、`BorrowLimitExceeded`、`OverdueLoanExists`、`ItemNotAvailable`、`ConcurrencyConflictError` | 单事务（BR-015） |
| UC-012 办理还书 | `CirculationService` | `FineCalculator`、`ReservationQueue`、`Loan`、`FineRecord`、`BookTitle` | Loan/Item/Title/Reservation/FineRecord/FineRule | `BusinessRuleViolation`（重复归还）、`ConfigurationError` | 单事务（BR-015） |
| UC-014 预约图书 | `ReservationService` | `ReservationQueue`、`BookTitle`、`Reservation` | Reader/Card/Title/Reservation | `ReservationNotAllowed`、`CardNotActiveError`、`PermissionDeniedError` | 单事务 |
| UC-013 查询借阅信息 | `CirculationService` | `Loan`、`FineRecord` | Reader/Loan/FineRecord | `PermissionDeniedError` | 只读 |
| UC-002 办理借阅证 | `CardService` | `BorrowCard`、`Reader` | Reader/Card | `PermissionDeniedError`、`BusinessRuleViolation` | 单事务 |
| UC-006 添加图书标题 | `CatalogService` | `BookTitle` | BookTitle | `PermissionDeniedError`、`ValidationError` | 单事务 |
| UC-008 添加馆藏副本 | `CatalogService` | `LibraryItemFactory`、`BookTitle`、`LibraryItem` | BookTitle/Item | `EntityNotFoundError`、`ValidationError` | 单事务 |
| UC-015 计算超期罚款 | `FineService` | `FineCalculator`、`FineRule`、`FineRecord`、`Loan` | Loan/FineRecord/FineRule/Item | `PermissionDeniedError`、`ConfigurationError`、`ValidationError` | 复用还书事务 / 单事务 |

---

## 8. 与上游及章程的追溯

| 设计决策 | 需求 / 规则 | 章程条款 |
| --- | --- | --- |
| 以用例为单元、Controller→Service→Domain 单向依赖 | NFR-001、NFR-002 | 第 4、5 条 |
| 权限校验在应用服务层 | BR-016、NFR-003 | 第 6 条 |
| 事务边界在应用服务、并发状态条件更新 | BR-015、NFR-004 | 第 4.1 条 |
| Repository 隔离 ORM、逻辑删除过滤 | BR-014、NFR-005、NFR-006 | 第 4.2/4.3 条 |
| 领域服务抽离规则、可单测 | NFR-002、NFR-007 | 第 7 条 |
| 设计模式落点（Strategy/Factory/Repository/Service Layer） | FR-016、BR-002、BR-003 | 第 5 条 |
| 文本化 UML、一制品一 trace | NFR-009、NFR-012 | 第 1、3 条 |
