# 实现任务分解（Implementation Tasks）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/16-tasks.md` |
| 版本 | v2（修订，待审查） |
| 日期 | 2026-10-02 |
| 上游文档 | `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/05-domain-model.md`、`specs/07-architecture.md`、`specs/09-design-model.md`、`specs/13-database-design.md`、`specs/14-api-spec.md`、`specs/15-test-plan.md` |
| 约束文档 | `specs/constitution.md` |
| 技术栈 | Python 3.10+ / FastAPI / SQLAlchemy / SQLite（Q10 裁决、NFR-005） |

> **基线规格（baseline specs）不可修改**：实现阶段（本文件所列全部任务）**禁止修改** `specs/` 目录下的任何文档（含本文件、需求/设计/接口/测试计划/章程等）。所有业务规则、用例、接口、表结构、状态码与错误码以基线规格为准，编码 Agent 如发现规格歧义须先在审查中澄清，不得自行改动规格（constitution 第 3 条变更流程）。

> **任务粒度**：每个任务均设计为「编码 Agent 一次可完成」的单元——一个任务聚焦一个模块/策略/用例，含明确的输入规格、可改文件范围、实现要求与验收标准。任务间存在 precede 依赖（见各任务「前置依赖」），建议按 T-01→T-02a→T-02b→T-02c→T-03→…→T-13 顺序推进。

---

## 任务总览

| 编号 | 任务 | 关联用例 | 关键规则 |
| --- | --- | --- | --- |
| T-01 | 初始化项目结构 | — | NFR-005、NFR-010 |
| T-02a | 实现领域值对象与枚举 | 全部 | NFR-002、BR-001~BR-017 |
| T-02b | 实现领域实体与状态机 | 全部 | NFR-002、BR-001~BR-017 |
| T-02c | 实现工厂与 Repository 抽象接口 | 全部 | NFR-005、NFR-006 |
| T-03 | 实现 Repository | 全部 | BR-014、BR-015、NFR-006 |
| T-04 | 实现借阅规则策略 | UC-002/011/016 | BR-002 |
| T-05 | 实现罚款规则策略 | UC-012/015/016 | BR-003、BR-004、BR-017 |
| T-06 | 实现读者和借阅证管理 | UC-001、UC-002 | BR-001、BR-012、BR-016 |
| T-07 | 实现图书标题和馆藏管理 | UC-006、UC-008、UC-010 | BR-006、BR-007、BR-016 |
| T-08 | 实现借书 | UC-011 ★ | BR-002、BR-005、BR-006、BR-012、BR-015、BR-017 |
| T-09 | 实现还书 | UC-012 ★ | BR-003、BR-004、BR-009、BR-010、BR-013、BR-015 |
| T-10 | 实现预约 | UC-014 ★ | BR-006、BR-008、BR-009、BR-010、BR-011、BR-012 |
| T-11 | 实现查询 | UC-013、UC-015(查询) | BR-013、BR-016 |
| T-12 | 实现管理员权限 | UC-004、UC-016 | BR-016、FR-004、FR-016 |
| T-13 | 完善测试 | 全部 | NFR-007 |

> 删除类接口（FR-003/005/007/009）本迭代**不实现**，对应任务（注销借阅证、删除管理员、删除标题、删除副本）不在本文件范围内，其测试待后续迭代补充（14-api-spec §1、15-test-plan §5）。

---

## T-01 初始化项目结构

- **任务编号**：T-01
- **任务目标**：搭建分层项目骨架与运行/测试基础设施，使应用可启动、数据库可初始化、种子数据可一键加载、测试可收集。
- **前置依赖**：无。
- **输入规格**：
  - `specs/07-architecture.md` §3.1（目录结构）、§2.4（Infrastructure 组成：`db.py`/`orm_models`/`repositories`/`mappers`/`seed.py`/`clock.py`）；
  - `specs/13-database-design.md`（全部表结构与索引、§6 逻辑删除与并发控制、WAL 建议）；
  - `specs/09-design-model.md` §2.6（系统日期由 `Clock` 注入，便于测试确定性）；
  - NFR-005（技术栈）、NFR-010（种子数据）。
- **允许修改文件**：
  - `pyproject.toml` / `requirements.txt`（依赖：`fastapi`、`uvicorn`、`sqlalchemy`、`pydantic`、`pytest`、`httpx`）；
  - `src/`（全部分层目录骨架）、`src/main.py`（FastAPI 应用入口）；
  - `src/infrastructure/db.py`、`src/infrastructure/clock.py`、`src/infrastructure/seed.py`；
  - `tests/conftest.py`（提供内存库/会话 fixture）、`README.md`（启动与演示说明）。
- **不允许修改文件**：`specs/**`（全部基线规格，含本文件）、`specs/constitution.md`；不得在本任务中实现任何业务规则（规则放 T-02a/T-02b/T-02c+）。
- **实现要求**：
  1. 按 `07-architecture.md` §3.1 创建 `src/api`、`src/application`、`src/domain`、`src/infrastructure`、`tests` 目录与 `__init__.py`；
  2. `db.py`：基于 SQLAlchemy 创建 `Engine`（SQLite 文件库，开发；集成测试用 `:memory:` 或临时文件库），开启 WAL；提供 `Session` 工厂与建表入口；
  3. `clock.py`：定义 `Clock` 接口（`today() -> date`、`now() -> datetime`）、`SystemClock`（运行时）与 `FixedClock`（测试注入固定日期，保证 `due_date`/逾期/保留期确定性，09-design §2.6）；
  4. `seed.py`：一键加载种子数据（读者按分类、图书标题与副本、图书管理员、系统管理员、借阅/罚款规则），供演示与测试（NFR-010）；
  5. `main.py`：装配 FastAPI 应用与路由（路由后续任务填充），提供健康检查便于冒烟测试。
- **验收标准**：
  - `pip install -e .` 成功，依赖版本符合 NFR-005；
  - 应用可启动（`uvicorn` 或 `TestClient` 导入 `app` 无报错）；
  - 执行 seed 后数据库表已创建且种子记录可查询（读者、标题、副本、管理员、两类规则齐全）；
  - `tests/conftest.py` 能提供独立内存库 fixture，pytest 可收集（即便暂无用例）。
- **建议测试**：应用启动冒烟（`TestClient.get("/health")` 或导入 `app` 返回 200）；seed 后对各表计数断言 > 0。

---

## T-02a 实现领域值对象与枚举

- **任务编号**：T-02a
- **任务目标**：实现领域公共构件——值对象、枚举与异常层级，纯 Python、无框架依赖，为实体（T-02b）与工厂/Repository 接口（T-02c）提供底层语义支撑（NFR-002）。
- **前置依赖**：T-01（目录骨架）。
- **输入规格**：
  - `specs/05-domain-model.md` §4（值对象与枚举）、§2（建模原则）；
  - `specs/07-architecture.md` §5.1（异常层级）、§7（规则落点）；
  - `specs/14-api-spec.md` §1.4（枚举取值须与接口对外枚举一致）。
- **允许修改文件**：
  - `src/domain/common/*`（`Money`、`Barcode`、`ISBN`、`ReaderNumber`、`BorrowPeriod` 等值对象；`ReaderCategory`、`CardStatus`、`ItemStatus`、`ItemType`、`Language`、`LoanStatus`、`ReservationStatus`、`FineStatus`、`Role` 共 9 个枚举；`DomainError` 异常层级）。
- **不允许修改文件**：`specs/**`；**禁止** `import fastapi` / `sqlalchemy` / 任何 ORM；禁止在此层包含业务规则或 HTTP 语义。
- **实现要求**：
  1. 值对象 `Money` 以「分」(int) 存储与比较，提供 `from_yuan`/`as_yuan` 与 `capped`（封顶 50.00 元，BR-004）；`Barcode`/`ISBN`/`ReaderNumber` 封装标识语义与基本校验；`BorrowPeriod` 封装期限；
  2. 9 个枚举取值严格与 `14-api-spec.md` §1.4 一致（`reader_category`/`item_type`/`card_status`/`item_status`/`loan_status`/`reservation_status`/`fine_status` 及 `Language`、`Role`）；
  3. 异常层级：`DomainError` → `BusinessRuleViolation`（子类 `CardNotActiveError`/`BorrowLimitExceeded`/`OverdueLoanExists`/`ItemNotAvailable`/`ReservationNotAllowed`/`InflightBusinessExists`）、`EntityNotFoundError`、`ValidationError`、`ConcurrencyConflictError`、`ConfigurationError`（仅**抛出**，不转 HTTP，07-architecture §5.2）。
- **验收标准**：
  - `domain.common` 可被脱离 Web/ORM 直接 `import` 与单元测试；
  - `Money` 以分比较精确，`capped` 封顶 50.00 元（BR-004）；枚举取值与接口对外枚举一致；
  - 异常仅抛出、不捕获、不转 HTTP（07-architecture §5.2）。
- **建议测试**：单元测试覆盖值对象比较/换算、枚举取值边界、异常层级抛出（`ValidationError` 等）。

---

## T-02b 实现领域实体与状态机

- **任务编号**：T-02b
- **任务目标**：实现领域实体与聚合根及状态机，纯 Python、无框架依赖、规则内聚（NFR-002），为 Repository（T-03）与应用服务（T-06~T-12）提供领域行为。
- **前置依赖**：T-02a（值对象/枚举/异常先行）。
- **输入规格**：
  - `specs/05-domain-model.md` §2（建模原则）、§3（核心类详述）、§6（状态机）、§7（继承）；
  - `specs/02-requirements.md` BR-001~BR-017；
  - `specs/07-architecture.md` §7（规则落点）。
- **允许修改文件**：
  - `src/domain/model/*`（Reader/StudentReader/TeacherReader、BorrowCard、BookTitle、LibraryItem/Book/Magazine/Thesis、Loan、Reservation、FineRecord、Librarian、SystemAdmin）。
- **不允许修改文件**：`specs/**`；**禁止** `import fastapi` / `sqlalchemy` / 任何 ORM；禁止在实体中写 SQL 或 HTTP 语义。
- **实现要求**：
  1. 实体行为：`Reader.current_loan_count`/`has_overdue`/`has_valid_card`；`BorrowCard.is_borrowable()`/`is_returnable()` 与状态机；`LibraryItem.is_available()`/`mark_borrowed()`/`mark_available()`/`mark_reserved()`/`mark_unavailable()`；`Loan.create(reader,item,policy,today,operator_id,operator_role)`（算 `due_date=today+loan_days`）、`overdue_days()`、`return_item()`；`Reservation.mark_ready()`（置 `expire_at=ready_at+3天`）、`is_expired()`、`cancel()`、`fulfill()`；`FineRecord` 仅产生 `UNPAID`；
  2. 状态机转换封装在实体内（05-domain §6），避免外部随意赋值；`Loan` 自然日口径 `due_date`/`overdue_days`（BR-017、Q9）；`Reservation.mark_ready` 保留期 = `+3天`（BR-010）；
  3. STI 子类行为正确（`StudentReader`/`TeacherReader`、`Book`/`Magazine`/`Thesis`），由 T-02c 工厂按判别列重建。
- **验收标准**：
  - `domain.model` 包可被脱离 Web/ORM 直接 `import` 与单元测试；
  - 状态机转换符合 05-domain §6；`Loan` 自然日口径 `due_date`/`overdue_days` 正确（BR-017、Q9）；`Reservation.mark_ready` 保留期 = `+3天`（BR-010）；
  - `Money` 比较精确（分），`capped` 封顶 50.00 元（BR-004）。
- **建议测试**：单元测试覆盖（对应 15-test-plan 单元用例）：状态机迁移、`Loan.due_date`/`overdue_days`、保留期计算、唯一键/枚举边界（`ValidationError`）。

---

## T-02c 实现工厂与 Repository 抽象接口

- **任务编号**：T-02c
- **任务目标**：实现工厂（按判别列构造正确子类）与 9 个 Repository 抽象接口（领域层定义、基础设施层实现，NFR-005），为 T-03 的 Repository 实现与 T-06~T-12 的应用服务提供契约。
- **前置依赖**：T-02a（值对象/枚举）、T-02b（实体）。
- **输入规格**：
  - `specs/05-domain-model.md` §7（继承/工厂/STI 映射策略）；
  - `specs/09-design-model.md` §2.3（Repository 接口约定）、§4.6；
  - `specs/07-architecture.md` §2.3（Repository 隔离 ORM 与领域模型）。
- **允许修改文件**：
  - `src/domain/factory.py` 或 `src/domain/model/*_factory.py`（`ReaderFactory`、`LibraryItemFactory`）；
  - `src/domain/repository/*`（9 个 Repository 抽象接口：`ReaderRepository`、`BorrowCardRepository`、`BookTitleRepository`、`LibraryItemRepository`、`LoanRepository`、`ReservationRepository`、`FineRecordRepository`、`BorrowPolicyRepository`、`FineRuleRepository`）。
- **不允许修改文件**：`specs/**`；接口层**禁止**包含 ORM 依赖或 SQL；仅声明抽象方法。
- **实现要求**：
  1. `ReaderFactory` 按 `ReaderCategory`→`StudentReader`/`TeacherReader`（STI 判别）；`LibraryItemFactory` 按 `ItemType`→`Book`/`Magazine`/`Thesis`；
  2. 9 个 Repository 接口遵循 09-design §2.3：通用方法 `get_by_id(id) -> Entity | None`（逻辑删除的实体视为不存在，由实现层附加 `deleted=0`）、`find_by_*(...) -> list[Entity]`、`save(entity)`/`add(entity)`、`exists*(...) -> bool`；返回**领域实体**（非 ORM 模型）；
  3. 接口方法签名与 09-design §2.3 / §4.6 一致，供 T-03 基础设施实现与 T-06~T-12 应用服务依赖注入。
- **验收标准**：
  - 工厂构造的子类与判别列一致（05-domain §7），可被 T-03 Mapper 复用；
  - 9 个 Repository 接口为抽象定义、无 ORM/SQL 依赖，方法签名覆盖实体增查与在途业务判定辅助；
  - `domain` 包整体可脱离 Web/ORM 直接 `import` 与单元测试。
- **建议测试**：单元测试工厂（经判别列重建子类）；接口仅做 ABC/类型校验，确保实现层可对接。

---

## T-03 实现 Repository

- **任务编号**：T-03
- **任务目标**：用 SQLAlchemy 实现 ORM 模型、Mapper 与 9 个 Repository，使领域实体可持久化，并保证逻辑删除与并发唯一性。
- **前置依赖**：T-01（db）、T-02a（值对象/枚举/异常）、T-02b（实体与状态机）、T-02c（工厂与 Repository 接口）。
- **输入规格**：
  - `specs/13-database-design.md` §2（11 张表字段）、§4（索引，含三条部分唯一索引）、§5（DDL 示例）、§6（逻辑删除与乐观锁）、§7（STI 映射策略）；
  - `specs/09-design-model.md` §2.3（Repository 接口约定）、§4.6；
  - `specs/07-architecture.md` §2.4（ORM 与领域实体分离、DTO 隔离）。
- **允许修改文件**：
  - `src/infrastructure/orm_models/*`（11 张表，含 CHECK 约束、部分唯一索引、乐观锁 `version`）；
  - `src/infrastructure/mappers/*`（ORM ↔ 领域实体转换，读取经工厂重建子类）；
  - `src/infrastructure/repositories/*`（9 个 Repository 实现）；
  - 可微调 `src/infrastructure/db.py`（建表/迁移）。
- **不允许修改文件**：`specs/**`；**禁止**把 ORM 模型直接作为接口出入参（须经 Mapper）；禁止在 Repository 中写业务规则。
- **实现要求**：
  1. ORM 模型与 13-database-design §2 字段、`version` 乐观锁、逻辑删除 `deleted` 一一对应；关键 CHECK 约束以 SQLite `CHECK` 实现（枚举合法性）；
  2. 三条部分唯一索引：`uq_cards_active_reader`（`WHERE deleted=0 AND status<>'CANCELLED'`）、`uq_loans_active_item`（`WHERE status='ACTIVE'`）、`uq_reservations_active`（`WHERE status IN ('WAITING','READY')`）（13-database-design §4、BR-001/015/Q6）；
  3. Mapper 将 STI 判别列（`reader_category`/`item_type`）映射回正确子类（09-design §7.3）；
  4. Repository 实现遵循 09-design §2.3：`get_by_id` 对逻辑删除实体返回 `None`（统一 `deleted=0` 过滤）、`save`/`add`/`exists*`；跨模块仅以标识符引用（不持有他模块实体）；
  5. 并发保障：`LibraryItem` 借出采用状态条件更新 + `version` 乐观锁，影响行数 0 → 调用方抛 `ConcurrencyConflictError`（BR-015）。
- **验收标准**：
  - 领域实体经 Repository 存取后行为等价（含子类类型、状态、金额分）；
  - 逻辑删除后 `get_by_id` 返回 `None`，但历史记录（loans/fine_records 无 `deleted`）永久保留（BR-014）；
  - 部分唯一索引在途业务场景下拒绝重复（一人一有效证、单副本在借、无重复有效预约）；
  - 乐观锁 `version` 在并发更新时递增并防止丢失更新。
- **建议测试**：集成测试（对应 NFR-006、TC-009 变体）：Repository+SQLite，逻辑删除后历史可查；部分唯一索引冲突抛错；乐观锁更新。

---

## T-04 实现借阅规则策略

- **任务编号**：T-04
- **任务目标**：实现 `BorrowPolicy` 策略对象与 `BorrowPolicyRepository`，提供额度/期限判定与应还日期计算，并注入种子默认规则。
- **前置依赖**：T-02a、T-02b、T-02c、T-03。
- **输入规格**：
  - `specs/05-domain-model.md` §3.13（`BorrowPolicy`）；
  - `specs/02-requirements.md` BR-002（额度/期限）、FR-016；
  - `specs/13-database-design.md` §2.9（`borrow_policies`：默认 专科生3/30、本科5/30、研究生10/60、博士15/60、教师20/90）。
- **允许修改文件**：
  - `src/domain/model/policy/borrow_policy.py`（或 `src/domain/policy/borrow_policy.py`）；
  - `src/infrastructure/repositories/borrow_policy_repository.py`、`src/infrastructure/seed.py`（写入 5 条默认规则）；
  - 可扩展 `src/domain/repository/` 中 `BorrowPolicyRepository` 接口。
- **不允许修改文件**：`specs/**`；不得改动罚款规则（T-05 负责）。
- **实现要求**：
  1. `BorrowPolicy` 含 `category`、`max_books`、`loan_days`、`within_limit(count)`、`due_date_from(borrow_date)`；
  2. `BorrowPolicyRepository.by_category(category)` 返回策略；
  3. seed 写入 5 种读者分类默认规则（BR-002），供借书与规则维护读取；
  4. 规则变更仅对未来生效（Q11），不在本任务处理写接口（写接口见 T-12）。
- **验收标准**：
  - `within_limit` 对本科生上限 5 判定正确；`due_date_from` 按自然日加期限（BR-017、Q9）；
  - 种子加载后 5 条规则齐全且可被 Repository 读取。
- **建议测试**：单元测试 `BorrowPolicy`（额度/期限/应还日期）；集成测试确认种子策略可加载（TC-002 办证、TC-004 借书将复用）。

---

## T-05 实现罚款规则策略

- **任务编号**：T-05
- **任务目标**：实现 `FineRule` 策略与 `FineCalculator` 纯函数计算（含封顶、两位小数、未超期返回 None、规则缺失抛 `ConfigurationError`），注入种子默认规则。
- **前置依赖**：T-02a、T-02b、T-02c、T-03。
- **输入规格**：
  - `specs/05-domain-model.md` §3.14（`FineRule`）、§3.15（`FineCalculator`）；
  - `specs/02-requirements.md` BR-003（日单价）、BR-004（封顶 50）、BR-013（仅 `UNPAID`）、BR-017（自然日/两位小数）；
  - `specs/13-database-design.md` §2.10（`fine_rules`：中文图书20、外文图书50、中文杂志10、外文杂志20、论文50 分/天，封顶 5000 分）。
- **允许修改文件**：
  - `src/domain/policy/fine_rule.py`、`src/domain/service/fine_calculator.py`；
  - `src/infrastructure/repositories/fine_rule_repository.py`、`src/infrastructure/seed.py`（写入 5 条默认规则）；
  - `src/domain/repository/` 中 `FineRuleRepository` 接口。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `FineRule`：`daily_rate`/`cap`（`Money`）、`capped(amount)`；
  2. `FineCalculator.overdue_days(loan, return_date)`（自然日，`max(0, ...)`）、`calculate(loan, return_date, rule) -> Money | None`（未超期返回 `None`，否则 `daily_rate×天数` 经 `capped` 封顶、两位小数）、`calculate_for_reader(loans, rules)`（管理员独立结算，UC-015）；
  3. 规则缺失（`FineRuleRepository.by_item_type` 返回空）→ 抛 `ConfigurationError`（映射 500 `RULE_NOT_CONFIGURED`，09-design §2.5）；
  4. 纯函数、无副作用、可脱离 Web 单测（NFR-002）。
- **验收标准**：
  - 中文图书超期 10 天 = 2.00 元、外文图书 3 天 = 1.50 元、论文计算值 >50 取封顶 50.00 元（BR-003/004）；
  - 未超期返回 `None`；规则缺失抛 `ConfigurationError`；金额均以分计算、对外元两位小数（14-api-spec §1.4）。
- **建议测试**：单元测试对应 TC-010（超期罚款计算、封顶、未超期不生成）；为 TC-015、TC-009 提供计算器基础。

---

## T-06 实现读者和借阅证管理

- **任务编号**：T-06
- **任务目标**：实现读者注册（`ReaderService.register`）与借阅证办理（`CardService.issue_card`），含 Controller、DTO、身份解析与权限校验、统一错误映射。
- **前置依赖**：T-02a、T-02b、T-02c、T-03、T-04（办证需唯一有效证判定）、T-01（clock/seed）。
- **输入规格**：
  - `specs/09-design-model.md` §3.5（UC-002）、§4.1~§4.2（Controller/Service 职责）；
  - `specs/14-api-spec.md` §2.1（注册读者）、§2.2（办理借阅证）、§1.2（鉴权头）、§1.3（错误码）；
  - `specs/03-use-cases.md` UC-001、UC-002；`specs/02-requirements.md` FR-001、FR-002、BR-001、BR-012、BR-016。
- **允许修改文件**：
  - `src/application/reader_service.py`、`src/application/card_service.py`；
  - `src/api/routers/reader.py`、`src/api/routers/card.py`、`src/api/schemas/*`（Pydantic DTO）；
  - `src/api/dependencies.py`（解析 `X-User-Id`/`X-Librarian-Id`/`X-Admin-Id` → `operator_id`/`operator_role`；多身份头 → `400 AMBIGUOUS_IDENTITY`，14-api-spec §1.2）、`src/api/error_handlers.py`（异常 → 统一响应体）。
- **不允许修改文件**：`specs/**`；业务规则判定不得写进 Controller（放 domain/service，constitution 第 5 条）。
- **实现要求**：
  1. `ReaderService.register(reader_no, name, reader_category, contact)`：必填/枚举校验 → `reader_no` 唯一键（`ValidationError`/`DUPLICATE_KEY`）→ `ReaderFactory` 构造 → 保存；
  2. `CardService.issue_card(operator_id, operator_role, reader_id)`：`require_role(SYSTEM_ADMIN)` → 读者存在且有效 → 无有效证（BR-001，`uq_cards_active_reader` 兜底）→ 生成全局唯一 `card_no` → `BorrowCard.issue(ACTIVE)` → 保存；
  3. Controller 仅做语法校验 DTO + 调用单一服务方法 + 序列化；权限在应用服务层校验（BR-016、G21）；
  4. 统一错误响应体 `{code,message,details}`（14-api-spec §1.3）。
- **验收标准**：
  - `POST /readers` → 201，返回 `reader_id`/`reader_no`/分类；重复 `reader_no` → 400 `DUPLICATE_KEY`；非法分类 → 400 `VALIDATION_FAILED`；
  - `POST /cards`（需 `X-Admin-Id`）→ 201，返回唯一 `card_no`/`ACTIVE`；非 `SYSTEM_ADMIN` → 403；读者已持有效证 → 409 `ACTIVE_CARD_EXISTS`；读者不存在 → 404；
  - `X-User-Id`+`X-Librarian-Id` 同携 → 400 `AMBIGUOUS_IDENTITY`。
- **建议测试**：TC-001（注册成功，单元）、TC-002（办证成功，单元）、TC-014（越权，集成）中 READER/LIBRARIAN 办证 403 部分；集成测试覆盖注册→办证端到端。

---

## T-07 实现图书标题和馆藏管理

- **任务编号**：T-07
- **任务目标**：实现图书标题与馆藏副本的新增与查询（`CatalogService`：`create_title`/`add_item`/`search_titles`），含 `LibraryItemFactory` 与 `available_count` 统计。
- **前置依赖**：T-02a、T-02b、T-02c、T-03（标题/副本 Repository）、T-04。
- **输入规格**：
  - `specs/09-design-model.md` §3.6（UC-006）、§3.7（UC-008）、§4.2（`CatalogService`）；
  - `specs/14-api-spec.md` §2.3（查询图书）、§2.9（添加标题）、§2.10（添加副本）；
  - `specs/03-use-cases.md` UC-006、UC-008、UC-010；`specs/02-requirements.md` FR-006、FR-008、FR-010，BR-006、BR-007、BR-016。
- **允许修改文件**：
  - `src/application/catalog_service.py`；
  - `src/api/routers/catalog.py`、`src/api/schemas/*`；
  - 可微调 `src/domain/factory.py`（`LibraryItemFactory` 已在 T-02c 定义，本任务使用）。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `create_title(operator_id, operator_role, payload)`：`require_role(LIBRARIAN, SYSTEM_ADMIN)` → 构造 `BookTitle`（`item_type` 决定罚款规则取值，BR-003）→ 保存；论文类 `isbn`/`publisher` 可空（C10）；
  2. `add_item(operator_id, operator_role, title_id, payload)`：标题存在且未删除 → `barcode` 全局唯一（`uq_items_barcode`）→ `LibraryItemFactory.create` 构造正确子类（初始 `AVAILABLE`）→ 保存；`language` 与 `item_type` 一致性校验；
  3. `search_titles(keyword?, isbn?, category_code?, item_type?, page, size)`：仅查未删除标题（BR-014），按 `idx_items_title_status` 统计 `available_count`（= 状态 `AVAILABLE` 副本数，BR-008 判定依据）；无匹配返回空列表（非错误）。
- **验收标准**：
  - `POST /titles` → 201；`POST /titles/{title_id}/items` → 201（`status=AVAILABLE`）；`GET /titles` → 200 含 `available_count`；
  - `READER` 调用写接口 → 403 `PERMISSION_DENIED`；`barcode` 重复 → 400 `VALIDATION_FAILED`；标题不存在 → 404；已删除标题不出现在查询结果；
  - 子类专属字段（论文 `advisor` 等）正确持久化与重建。
- **建议测试**：集成测试覆盖添加标题/副本、查询可借数、权限拒绝、唯一约束；关联 UC-008 基本/异常流。

---

## T-08 实现借书

- **任务编号**：T-08
- **任务目标**：实现借书用例（`CirculationService.borrow_book`），含 `LendingEligibility` 资格校验、单事务、副本状态条件更新与并发唯一性。
- **前置依赖**：T-02a、T-02b、T-02c、T-03、T-04（BorrowPolicy）、T-06（读者/证）、T-07（副本）。
- **输入规格**：
  - `specs/09-design-model.md` §3.1（UC-011）、§4.3、§4.5（`LendingEligibility`）、§6（序列）；
  - `specs/14-api-spec.md` §2.4（办理借书）；
  - `specs/03-use-cases.md` UC-011；`specs/02-requirements.md` FR-011，BR-002、BR-005、BR-006、BR-012、BR-015、BR-016、BR-017。
- **允许修改文件**：
  - `src/application/circulation_service.py`（`borrow_book`）；
  - `src/domain/service/lending_eligibility.py`；
  - `src/api/routers/circulation.py`、`src/api/schemas/*`。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `borrow_book(operator_id, operator_role, reader_id, barcode)`：`require_role(LIBRARIAN, SYSTEM_ADMIN)`；未指定 `reader_id` → `PermissionDeniedError`；
  2. 加载 `Reader`/`BorrowCard`/`LibraryItem`/该读者 `Loan`/`BorrowPolicy`；
  3. `LendingEligibility.check` 顺序：卡片可借（BR-012）→ 额度未超（BR-002）→ 无超期未还（BR-005），不通过抛对应 `BusinessRuleViolation` 子类（`CARD_NOT_ACTIVE`/`BORROW_LIMIT_EXCEEDED`/`OVERDUE_LOAN_EXISTS`/`ITEM_NOT_AVAILABLE`）；
  4. `Loan.create` 算 `due_date`、`operator_id`/`operator_role`；`item.mark_borrowed()` 状态条件更新（`WHERE status='AVAILABLE' AND version=...`），影响行 0 → `ConcurrencyConflictError`（BR-015、`uq_loans_active_item` 兜底）；
  5. 单事务提交（任一步失败回滚，借阅记录与副本状态均不变）。
- **验收标准**：
  - `POST /loans`（`X-Librarian-Id` + `reader_id` + `barcode`）→ 201，返回 `loan_id`/`due_date`/`operator_id`；
  - 证非 `ACTIVE` → 409；额度满 → 409（含 `current`/`limit`）；超期未还 → 409；副本非 `AVAILABLE` → 404/409；`READER` 发起 → 403；并发借同一副本仅一个 201、另一个 409 `CONCURRENCY_CONFLICT`（BR-015）。
- **建议测试**：TC-003、TC-004（集成）、TC-005、TC-006、TC-007（单元/集成）、TC-016（并发集成）；对应 UC-011 关键验收点。

---

## T-09 实现还书

- **任务编号**：T-09
- **任务目标**：实现还书用例（`CirculationService.return_book`），含超期罚款生成（复用 `FineCalculator`/`FineRule`）、预约到书分配（`ReservationQueue.allocate`）、保留期与事务回滚。
- **前置依赖**：T-02a、T-02b、T-02c、T-03、T-05（罚款）、T-08（借书前置）、T-10（预约分配依赖 `ReservationQueue`，**其 `allocate`/`release_expired` 方法必须先于本任务完成**）。
- **输入规格**：
  - `specs/09-design-model.md` §3.2（UC-012）、§4.5（`ReservationQueue`）；
  - `specs/14-api-spec.md` §2.5（办理还书）、§2.6（罚款）；
  - `specs/03-use-cases.md` UC-012；`specs/02-requirements.md` FR-012，BR-003、BR-004、BR-009、BR-010、BR-013、BR-015、BR-017；
  - `specs/12-sequence-return-book.puml`（顺序参考）。
- **允许修改文件**：
  - `src/application/circulation_service.py`（`return_book`）；
  - `src/api/routers/circulation.py`、`src/api/schemas/*`；
  - 可微调 `src/application/fine_service.py`（罚款生成可由还书内部调用 `FineCalculator` 完成；独立查询见 T-11、手动结算见 T-12）。
  - **不修改** `src/domain/service/reservation_queue.py`：本任务仅调用 T-10 已实现的 `ReservationQueue.allocate`/`release_expired`，不在本任务内改动该文件。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `return_book(operator_id, operator_role, reader_id, loan_id)`：`require_role(LIBRARIAN, SYSTEM_ADMIN)`；加载未归还 `Loan`（不存在/已归还 → 404 / 409 `LOAN_ALREADY_RETURNED`）；借阅证挂失/冻结/注销仍允许归还（BR-012）；
  2. `loan.return_item(today, operator)`；`overdue_days>0` → `FineCalculator.calculate` 生成 `FineRecord(UNPAID)`；规则缺失（`FineRule` 未配置）→ `ConfigurationError` 且随还书事务整体回滚（BR-015）；
  3. 标题有有效预约 → `ReservationQueue.allocate(item)`：副本置 `RESERVED`、队首预约置 `READY`、`expire_at=ready_at+3天`（BR-009/010）；否则 `item.mark_available()`；
  4. 单事务提交（BR-015）。
- **验收标准**：
  - `POST /loans/{loan_id}/return` → 200，返回 `returned_at`/`overdue_days`/`fine_amount`/`fine_status`/`item_disposition`（`AVAILABLE` 或 `RESERVED_TO:<reader_id>`）；
  - 应还日当日归还：无罚款、副本 `AVAILABLE`；超期：生成 `UNPAID` 罚款（封顶 50）；有预约：副本 `RESERVED` 且队首 `READY`；规则缺失 → 500 `RULE_NOT_CONFIGURED` 并回滚；重复归还 → 409；`READER` 发起 → 403。
- **建议测试**：TC-008（还书成功）、TC-009（修订：记录不存在/`RETURNED` → 404）、TC-010（超期罚款，集成变体）、TC-017（到书分配，集成）。

---

## T-10 实现预约

- **任务编号**：T-10
- **任务目标**：实现预约创建（`ReservationService.create_reservation`）与 FIFO 入队，并提供到书分配/`release_expired`（保留期超时释放）能力（后者由还书或查询/定时触发，不实现读者主动取消，Q12）。
- **前置依赖**：T-02a、T-02b、T-02c、T-03、T-06（读者/证）、T-07（标题/副本）。
- **输入规格**：
  - `specs/09-design-model.md` §3.3（UC-014）、§4.5（`ReservationQueue`）；
  - `specs/14-api-spec.md` §2.8（预约图书）；
  - `specs/03-use-cases.md` UC-014；`specs/02-requirements.md` FR-014，BR-006、BR-008、BR-009、BR-010、BR-011、BR-012、BR-016；
  - `specs/12-sequence-reserve-book.puml`（顺序参考）。
- **允许修改文件**：
  - `src/application/reservation_service.py`；
  - `src/domain/service/reservation_queue.py`（`enqueue`/`next_in_line`/`allocate`/`release_expired`）；
  - `src/api/routers/reservation.py`、`src/api/schemas/*`。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `create_reservation(operator_id, operator_role, reader_id, title_id)`：`require_role(READER, LIBRARIAN, SYSTEM_ADMIN)`；`READER` 强制 `reader_id==operator_id`（数据归属，BR-016）；
  2. `BorrowCard.is_borrowable()`（BR-012）；`ReservationQueue.enqueue` 校验：标题下无 `AVAILABLE` 副本（BR-008）、有效预约数 <3（BR-011）、无重复有效预约（Q6，`uq_reservations_active` 兜底）→ 否则 `ReservationNotAllowed`（`:AVAILABLE_EXISTS`/`:LIMIT_REACHED`/`:DUPLICATE`）；
  3. 创建 `WAITING` 预约按 `created_at` 入 FIFO；`queue_position` 为视图层动态计算（不持久化，14-api-spec §2.8）；
  4. `allocate`（T-09 调用）：队首 `READY`+`expire_at=ready_at+3天`；`release_expired`：保留期超时 → `CANCELLED` 释放给下一位，不产生罚款（BR-010）；本迭代不实现读者主动取消（Q12）。
- **验收标准**：
  - `POST /reservations` → 201，返回 `reservation_id`/`queue_position`/`WAITING`；存在 `AVAILABLE` 副本 → 409 `AVAILABLE_EXISTS`；上限 3 → 409 `LIMIT_REACHED`；重复有效预约 → 409 `DUPLICATE`；证非 `ACTIVE` → 409 `CARD_NOT_ACTIVE`；读者他人预约 → 403；
  - `release_expired` 使超期 `READY` 预约 `CANCELLED` 并释放给下一位（TC-018）。
- **建议测试**：TC-012（预约成功，集成）、TC-013（重复预约失败，单元）、TC-017、TC-018（分配/超时，集成）；对应 UC-014 关键验收点。

---

## T-11 实现查询

- **任务编号**：T-11
- **任务目标**：实现借阅信息查询（`CirculationService.list_loans`，UC-013）与未缴罚款查询（`FineService.list_unpaid`，UC-015 查询部分），均为只读/低写场景。本任务范围仅包含查询（`list_loans`、`list_unpaid`）；`POST /fines/calculate` 手动结算归入 T-12（管理员权限）实现。
- **前置依赖**：T-02a、T-02b、T-02c、T-03、T-05（罚款规则/计算器）、T-08、T-09、T-10。
- **输入规格**：
  - `specs/09-design-model.md` §3.4（UC-013）、§3.8（UC-015 独立查询）、§4.2；
  - `specs/14-api-spec.md` §2.7（查询借阅信息）、§2.6（`GET /fines?reader_id=&status=UNPAID`）；
  - `specs/03-use-cases.md` UC-013、UC-015（查询/结算）；`specs/02-requirements.md` FR-013、FR-015，BR-013、BR-016。
- **允许修改文件**：
  - `src/application/circulation_service.py`（`list_loans`）；
  - `src/application/fine_service.py`（`list_unpaid`）；
  - `src/api/routers/circulation.py`、`src/api/routers/fine.py`、`src/api/schemas/*`。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `list_loans(operator_id, operator_role, reader_id)`：只读；`require_role(READER, LIBRARIAN, SYSTEM_ADMIN)`；`READER` 强制 `reader_id==operator_id`；检索该读者全部 `Loan`（含历史/在借）与关联 `FineRecord`，计算每条 `is_overdue(today)`；无记录返回空列表（成功）；
  2. `FineService.list_unpaid(operator_id, operator_role, reader_id)`：`require_role(LIBRARIAN, SYSTEM_ADMIN)`；`GET /fines?reader_id=&status=UNPAID` → 返回 `UNPAID` 罚款集合（含 `overdue_days`/`daily_rate`/`amount` 元/`status`），无记录返回空列表；
  3. 错误码：`READER` 查他人 → 403；读者不存在 → 404（14-api-spec §2.7）。
- **验收标准**：
  - `GET /readers/me/loans`（或 `GET /loans?reader_id=`）→ 200，列表含 `due_date`/`is_overdue`/`fine_amount`/`fine_status`；空列表为成功；
  - `GET /fines?reader_id=1&status=UNPAID` → 200，返回 `FineRecord` 列表；`READER` 调用 → 403；`loan_id` 无效 → 404。
- **建议测试**：TC-011（查询借阅信息，集成）、TC-015（罚款查询部分，集成；结算部分对应的 403/`RULE_NOT_CONFIGURED` 亦在本任务内验证）。

---

## T-12 实现管理员权限（规则维护与图书管理员账号）

- **任务编号**：T-12
- **任务目标**：实现系统管理员专属操作——借阅/罚款规则维护（`PolicyService`）与图书管理员账号添加（`AdminService.add_librarian`），并统一 `require_role` 权限依赖与错误映射，覆盖全部越权路径。
- **前置依赖**：T-02a、T-02b、T-02c、T-03、T-04、T-05（规则读写）。
- **输入规格**：
  - `specs/09-design-model.md` §3.6 之外、§4.2（`PolicyService`/`AdminService`）、§4（权限）；
  - `specs/14-api-spec.md` §2.11（维护规则）、§2.2 鉴权；
  - `specs/03-use-cases.md` UC-004、UC-016；`specs/02-requirements.md` FR-004、FR-016，BR-016；
  - `specs/07-architecture.md` §4（用例—角色矩阵）。
- **允许修改文件**：
  - `src/application/policy_service.py`、`src/application/admin_service.py`、`src/application/fine_service.py`（`calculate` 手动结算，承接 T-11 移出的手动结算职责）；
  - `src/api/routers/policy.py`、`src/api/routers/admin.py`、`src/api/routers/fine.py`、`src/api/schemas/*`；
  - `src/api/dependencies.py`（确保全局统一的 `require_role`/`operator` 解析）。
- **不允许修改文件**：`specs/**`。
- **实现要求**：
  1. `PolicyService.save_borrow_policy(...)`/`save_fine_rule(...)`：`require_role(SYSTEM_ADMIN)`；参数合法（非负、非空、枚举已知）→ 保存/更新（Q11：仅对未来生效）；非法 → `ValidationError` 且原值不变；对外金额元换算为分存储（14-api-spec §1.4）；
  2. `AdminService.add_librarian(...)`：`require_role(SYSTEM_ADMIN)`；工号唯一校验 → 创建 `Librarian`（逻辑删除，BR-014）；
  3. `FineService.calculate(operator_id, operator_role, reader_id | loan_id)`（手动结算，UC-015）：`require_role(LIBRARIAN, SYSTEM_ADMIN)`；按 `loan_id`/`reader_id` 经 `FineCalculator` 计算逾期罚款并生成 `UNPAID` `FineRecord`；规则缺失（`FineRule` 未配置）→ `ConfigurationError` 随事务回滚（TC-015）；本任务承接 T-11 范围说明中移出的「手动结算」职责；
  4. 统一错误映射：400 `VALIDATION_FAILED`、403 `PERMISSION_DENIED`、404 `NOT_FOUND`、409 `BUSINESS_RULE_VIOLATION`、409 `CONCURRENCY_CONFLICT`、500 `RULE_NOT_CONFIGURED`（07-architecture §5.3）；
  5. **范围说明**：删除类接口（FR-003/005/007/009）本迭代不实现（14-api-spec §1），故 `AdminService.delete_librarian`（FR-005）不在此任务；如预留接口须显式返回「未实现」或留待后续迭代。
- **验收标准**：
  - `PUT /policies/borrow-rules` 与 `PUT /policies/fine-rules`（需 `X-Admin-Id`）→ 200；负数/空值/未知枚举 → 400；非 `SYSTEM_ADMIN` → 403；
  - `POST /admins`（UC-004，需 `X-Admin-Id`）→ 创建 `LIBRARIAN`；工号重复 → 400；非 admin → 403；
  - `POST /fines/calculate`（UC-015 手动结算，需 `X-Librarian-Id`/`X-Admin-Id`）→ 生成 `UNPAID` 罚款；`READER` 调用 → 403；规则缺失 → 500 `RULE_NOT_CONFIGURED` 并回滚（TC-015）；
  - 全部受限用例越权路径测试齐备（TC-014 覆盖 `READER` 越权借书/办证/维护规则/查他人）。
- **建议测试**：TC-014（权限，集成）、TC-015（结算 403 与 `RULE_NOT_CONFIGURED` 回滚，集成）；规则维护单测（参数校验、仅未来生效 Q11）。

---

## T-13 完善测试

- **任务编号**：T-13
- **任务目标**：补齐 `specs/15-test-plan.md` 的 TC-001~TC-018 单元/集成/接口测试，确保核心用例成功路径与关键异常路径（含并发与预约分配）全部自动化覆盖。
- **前置依赖**：T-01、T-02a、T-02b、T-02c、T-03~T-12（被测实现）。
- **输入规格**：
  - `specs/15-test-plan.md`（TC-001~TC-018、§1 测试策略与 §1.1 环境、§3 类型汇总）；
  - `specs/07-architecture.md` §2.5（测试层目录）、NFR-007（可测试性）。
- **允许修改文件**：
  - `tests/unit/domain/*`（额度/期限/罚款/预约 FIFO/状态机，mock Repository，无 DB/Web）；
  - `tests/integration/*`（Repository+SQLite 内存库、事务回滚、并发借阅冲突、逻辑删除后历史可查）；
  - `tests/api/*`（FastAPI `TestClient` 核心用例成功/异常/越权路径）；
  - `tests/conftest.py`（内存库、种子、固定 `Clock` 注入）。
- **不允许修改文件**：`specs/**`（含本文件与测试计划）；不得为测试而修改生产代码规则（如需改实现应回到对应任务并同步审查）。
- **实现要求**：
  1. 单元测试（T-02a/T-02b/T-02c/T-04/T-05 规则）：mock Repository，覆盖 TC-001、TC-002、TC-003、TC-005、TC-006、TC-007、TC-010、TC-013（合计 8 项，15-test-plan §3）；
  2. 集成测试（覆盖 10 项）：TC-004、TC-008、TC-009（修订）、TC-011、TC-012、TC-014、TC-015、TC-016（并发借书，多线程/协程同时 `POST /loans`，验证 409 `CONCURRENCY_CONFLICT` 与 `uq_loans_active_item`）、TC-017（到书分配 FIFO）、TC-018（保留期超时释放）；
  3. 接口测试：以 `TestClient` 驱动核心用例成功/异常/越权（NFR-003、NFR-007）；
  4. 确定性日期：经 `Clock` 注入 `FixedClock`，保证 `due_date`/逾期/保留期可复现。并发测试（TC-016）使用独立临时文件库（非 `:memory:`），确保多线程可访问；SQLAlchemy 引擎配置 `check_same_thread=False` 和 `poolclass=StaticPool`；使用 `threading` 或 `asyncio` 同时发送两个 `POST /loans`，验证仅一个 `201`、另一个 `409 CONCURRENCY_CONFLICT`。
- **验收标准**：
  - `pytest` 全部通过（无强制覆盖率阈值，但核心用例与关键异常必覆盖，架构 §2.5）；
  - TC-001~TC-018 均存在对应测试且可复现；并发（TC-016）与预约分配/超时（TC-017/TC-018）集成测试通过；
  - 删除类接口（FR-003/005/007/009）对应的测试按 15-test-plan §5 明确标注「待后续迭代补充」，不得伪造。
- **建议测试**：执行 `pytest` 并产出结果；对照 15-test-plan §3 类型汇总与 §4 追溯矩阵核对覆盖率。

---

## 附：实现约束速查

- **分层依赖**（NFR-001）：Presentation → Application → Domain → Infrastructure，单向；Controller 不含业务判断（constitution 第 5 条）。
- **规则落点**（NFR-002、constitution 第 5 条）：额度/期限/罚款/预约队列/状态机均在 `src/domain`，可被脱离 Web 单测。
- **权限**（BR-016、NFR-003）：权限校验在应用服务层 `require_role` + 数据归属；越权必须 403。
- **事务与并发**（BR-015、NFR-004）：一个应用服务方法 = 一个事务；借书/还书/预约分配同事务；并发借同一副本仅一个成功（状态条件更新 + 部分唯一索引）。
- **技术栈**（NFR-005）：Python 3.10+ / FastAPI / SQLAlchemy / SQLite；ORM 隔离、逻辑删除（BR-014）。
- **基线不可改**：实现阶段禁止修改 `specs/**` 与 `constitution.md`（见文件头声明）。
