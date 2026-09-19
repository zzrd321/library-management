# 软件架构说明（Architecture）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/07-architecture.md` |
| 版本 | v1（待审查） |
| 日期 | 2026-09-19 |
| 上游文档 | `specs/02-requirements.md`、`specs/05-domain-model.md` |
| 约束文档 | `specs/constitution.md` |
| 对应模型 | `specs/08-package-diagram.puml`（包图，另行维护） |

> 技术栈（Q10 裁决）：**Python 3.10+ / FastAPI / SQLAlchemy / SQLite**（NFR-005）。
> 架构约束来源：`constitution.md` 第 4 条（分层与 MVC）、第 5 条（业务规则不得写在 Controller）、第 6 条（权限控制）。

---

## 1. 架构总览

采用**分层架构 + MVC**：表现层（Controller）承接 HTTP 协议与鉴权入口，应用服务层编排用例与事务，领域层承载全部业务规则，基础设施层负责持久化，测试层覆盖三层验证。

```
┌──────────────────────────────────────────────────────────┐
│ Test Layer             单元测试 / 集成测试 / 接口测试      │
├──────────────────────────────────────────────────────────┤
│ Presentation Layer     FastAPI Router / Controller / DTO  │
│                        （MVC 的 V + C）                   │
├──────────────────────────────────────────────────────────┤
│ Application Service    用例编排、事务边界、权限校验        │
├──────────────────────────────────────────────────────────┤
│ Domain Layer           Entity / Value Object / Policy /    │
│                        Domain Service（MVC 的 M）         │
├──────────────────────────────────────────────────────────┤
│ Infrastructure         Repository 实现 / ORM / DB / Clock  │
└──────────────────────────────────────────────────────────┘
```

### 1.1 依赖方向（强制，NFR-001）

| 层 | 可依赖 | 禁止依赖 |
| --- | --- | --- |
| Presentation | Application Service、DTO | Domain 规则实现、Repository 实现、ORM Session |
| Application Service | Domain、Repository **接口**、DTO | Controller、HTTP 对象 |
| Domain | 仅本层 + 标准库 | 任何上层、ORM、框架注解 |
| Infrastructure | Domain 定义的接口、ORM | Controller、Application Service |
| Test | 全部（仅测试期） | —— |

### 1.2 MVC 映射

| MVC 角色 | 本系统承载者 |
| --- | --- |
| Model（模型） | Domain Layer（实体、值对象、策略、领域服务）+ Application Service（用例模型） |
| View（视图） | 接口响应 DTO（Pydantic Schema）/ 未来可选轻量前端 |
| Controller（控制器） | FastAPI 路由处理函数：参数校验、鉴权入口、调用单一应用服务方法、序列化响应 |

---

## 2. 各层职责

### 2.1 Presentation Layer / Controller Layer（表现层）

- **职责**：路由与 HTTP 协议处理；请求参数校验（Pydantic Schema）；鉴权入口（解析 `user_id` / `librarian_id` / `admin_id`）；调用**单一**应用服务方法；将结果序列化为响应；异常 → HTTP 状态码映射。
- **组成**：`api/routers/*.py`、`api/schemas/*.py`（DTO）、`api/dependencies.py`（身份与权限依赖）、`api/error_handlers.py`。
- **禁止（constitution 第 5 条）**：额度判定、期限计算、罚款计算、预约队列排序、状态机分支判断、SQL、直接访问 Repository。
- **允许**：必填/类型/格式/枚举取值范围等语法性校验。

### 2.2 Application Service Layer（应用服务层）

- **职责**：用例编排（一次请求 = 一个应用服务方法）；**事务边界**；权限与数据归属校验；加载聚合 → 调用领域对象与领域服务 → 持久化；组装 DTO。
- **组成**：按模块划分的 `*_service.py`，如 `CirculationService.borrow_book(...)`。
- **粒度**：一个方法对应一个用例的一个完整业务动作；不跨用例耦合，不做过细拆分。

### 2.3 Domain Layer（领域层）

- **职责**：全部业务规则与不变量（NFR-002）；实体状态机；策略计算；跨实体规则（领域服务）；定义 Repository 接口。
- **组成**（见 `specs/05-domain-model.md`）：实体（Reader / BorrowCard / BookTitle / LibraryItem / Loan / Reservation / FineRecord / Librarian / SystemAdmin）、值对象与枚举、策略对象（BorrowPolicy、FineRule）、领域服务（FineCalculator、ReservationQueue、LendingEligibility）、Repository 抽象接口。
- **约束**：纯 Python，不引入 FastAPI / SQLAlchemy；可被脱离 Web 框架的单元测试直接调用。

### 2.4 Infrastructure / Persistence Layer（基础设施层）

- **职责**：Repository 接口实现（SQLAlchemy）；ORM 模型与领域对象的映射（Mapper）；数据库会话与事务（Unit of Work）；SQLite 连接与初始化；种子数据；时钟（Clock）。
- **组成**：`infrastructure/db.py`、`orm_models/`、`repositories/`、`mappers/`、`seed.py`、`clock.py`。
- **约束**：ORM 模型与领域实体分离；禁止把 ORM 模型直接作为接口出入参（NFR-001、DTO 隔离）。

### 2.5 Test Layer（测试层）

| 层级 | 目录 | 覆盖内容 | 依据 |
| --- | --- | --- | --- |
| 单元测试 | `tests/unit/domain/` | 额度与期限、罚款计算与封顶、预约 FIFO 与保留期、状态机 | NFR-002、NFR-007 |
| 集成测试 | `tests/integration/` | Repository + SQLite、事务回滚、并发借阅冲突、逻辑删除后历史可查 | NFR-004、NFR-006 |
| 接口测试 | `tests/api/` | 核心用例成功路径、异常路径、越权路径 | NFR-003、NFR-007 |

原则（J28）：测试数据独立构造；集成测试用内存/独立测试库；不依赖开发库残留数据；无强制行覆盖率阈值，但核心用例与关键异常场景必须覆盖。

---

## 3. 主要模块

模块按业务主题纵向切分，每个模块在四层中各司其职。

| 模块 | 业务内容 | 核心领域对象 | 应用服务 | 路由前缀 |
| --- | --- | --- | --- | --- |
| **reader** | 读者注册、查询与分类管理 | `Reader`、`StudentReader`、`TeacherReader` | `ReaderService` | `/readers` |
| **card** | 借阅证办理、注销、状态变更 | `BorrowCard` | `CardService` | `/cards` |
| **catalog** | 图书标题与馆藏副本的增删改查 | `BookTitle`、`LibraryItem`、`Book`、`Magazine`、`Thesis` | `CatalogService` | `/titles`、`/items` |
| **circulation** | 办理借书、办理还书、借阅查询 | `Loan`、`LendingEligibility` | `CirculationService` | `/loans` |
| **reservation** | 预约创建、队列分配、超时释放 | `Reservation`、`ReservationQueue` | `ReservationService` | `/reservations` |
| **fine** | 超期罚款计算与记录查询 | `FineRecord`、`FineCalculator`、`FineRule` | `FineService` | `/fines` |
| **admin** | 管理员账号、借阅规则与罚款规则维护 | `Librarian`、`SystemAdmin`、`BorrowPolicy`、`FineRule` | `AdminService`、`PolicyService` | `/admins`、`/policies` |

**模块协作**：`circulation` 归还时调用 `fine`（罚款计算）与 `reservation`（到书分配），组合发生在**应用服务层**；领域层之间仅以标识符互相引用，不直接持有他模块实体对象。

### 3.1 目录结构建议

```
src/
  api/
    routers/           reader.py card.py catalog.py circulation.py reservation.py fine.py admin.py
    schemas/           DTO（Pydantic 请求/响应模型）
    dependencies.py    身份解析与权限依赖
    error_handlers.py  异常 → HTTP 映射
  application/
    reader_service.py card_service.py catalog_service.py
    circulation_service.py reservation_service.py fine_service.py
    admin_service.py policy_service.py
  domain/
    model/             reader.py card.py catalog.py loan.py reservation.py fine.py admin.py
    policy/            borrow_policy.py fine_rule.py
    service/           fine_calculator.py reservation_queue.py lending_eligibility.py
    repository/        Repository 抽象接口
    common/            Money、Barcode、ISBN、枚举、DomainError
  infrastructure/
    db.py orm_models/ repositories/ mappers/ seed.py clock.py
tests/
  unit/ integration/ api/
```

---

## 4. 权限控制策略

### 4.1 角色与判定位置（BR-016、G21）

- 固定三角色 `READER` / `LIBRARIAN` / `SYSTEM_ADMIN`，静态判定，不实现可配置权限点（G20）。
- 无真实登录与会话：请求携带 `user_id` / `librarian_id` / `admin_id`；身份解析在表现层依赖完成，**权限判定在应用服务层执行**（constitution 第 6.3 条）。
- 不得仅依赖前端隐藏或 Controller 单点判断作为唯一防线。

### 4.2 用例—角色矩阵（与 BR-016 一致）

| 用例 | READER | LIBRARIAN | SYSTEM_ADMIN |
| --- | :-: | :-: | :-: |
| 注册读者账号 | 允许（注册前无角色） | — | — |
| 办理 / 删除借阅证 | ✗ | ✗ | ✓ |
| 添加 / 删除图书管理员 | ✗ | ✗ | ✓ |
| 添加 / 删除图书标题、馆藏副本 | ✗ | ✓ | ✓ |
| 查询图书 | ✓ | ✓ | ✓ |
| 办理借书 / 办理还书 | ✗（不得自行发起） | ✓（代理经办） | ✓ |
| 查询借阅信息 | ✓（仅本人） | ✓ | ✓ |
| 预约图书 | ✓（本人） | ✓ | ✓ |
| 计算超期罚款（查询/手动结算） | ✗ | ✓ | ✓ |
| 维护借阅规则与罚款规则 | ✗ | ✗ | ✓ |

### 4.3 数据归属校验

- 读者只能查询与操作**本人**的借阅、预约、罚款数据；跨读者访问一律拒绝（BR-016、UC-013/014 异常流）。
- 实现方式：应用服务方法先经 `require_role(...)` 校验角色，再校验 `resource.reader_id == operator_id`（读者角色时）。
- 所有越权路径必须有对应失败测试（NFR-003）。

---

## 5. 异常处理策略

### 5.1 异常分层

```
DomainError（领域异常，定义于 domain/common）
  ├─ BusinessRuleViolation       业务规则被违反
  │    ├─ CardNotActiveError     借阅证状态不允许借书（BR-012）
  │    ├─ BorrowLimitExceeded    超过借阅额度（BR-002）
  │    ├─ OverdueLoanExists      存在超期未还（BR-005）
  │    ├─ ItemNotAvailable       副本不可借（BR-006）
  │    ├─ ReservationNotAllowed  存在可借副本 / 超上限 / 重复预约（BR-008、BR-011）
  │    └─ InflightBusinessExists 存在在途业务，拒绝删除（Q2/Q4/Q5）
  ├─ EntityNotFoundError         实体不存在或已删除
  ├─ ValidationError             值对象/参数不合法（唯一键冲突等）
  ├─ ConcurrencyConflictError    并发借阅冲突（BR-015）
  └─ ConfigurationError          规则缺失（FineRule 未配置）
PermissionDeniedError（应用服务层抛出，越权访问）
```

### 5.2 处理约定

| 层 | 处理方式 |
| --- | --- |
| Domain | 只**抛出**领域异常，不捕获、不转换为 HTTP 语义；异常消息面向业务 |
| Application Service | 捕获基础设施异常并转换为领域语义异常；事务回滚；不吞掉异常 |
| Presentation | 统一异常处理器映射为 HTTP 状态码与标准错误响应体（DTO） |

### 5.3 错误响应与状态码映射

| 异常 | HTTP | 错误码 | 典型场景 |
| --- | --- | --- | --- |
| `ValidationError` | 400 | `VALIDATION_FAILED` | 必填缺失、唯一键冲突 |
| `PermissionDeniedError` | 403 | `PERMISSION_DENIED` | 角色不符、跨读者访问 |
| `EntityNotFoundError` | 404 | `NOT_FOUND` | 读者/副本/记录不存在 |
| `BusinessRuleViolation` | 409 | `BUSINESS_RULE_VIOLATION` | 超额度、超期未还、状态非法、在途业务 |
| `ConcurrencyConflictError` | 409 | `CONCURRENCY_CONFLICT` | 并发借阅同一副本 |
| `ConfigurationError` | 500 | `RULE_NOT_CONFIGURED` | 罚款规则缺失 |
| 未捕获异常 | 500 | `INTERNAL_ERROR` | 兜底，记录日志后返回通用错误 |

统一响应体：`{ "code": "...", "message": "...", "details": {...} }`；禁止把异常堆栈直接返回给客户端。

---

## 6. 事务边界

### 6.1 原则（BR-015、NFR-004）

- **一个应用服务方法 = 一个事务**（Unit of Work）。事务在应用服务层开启与提交，领域层不感知事务。
- 必须以事务保证的用例：**办理借书**、**办理还书**（含罚款生成与预约分配）。
- 事务范围：聚合加载 → 领域规则计算 → 状态变更 → 持久化，全部成功才提交；任一步失败整体回滚。

### 6.2 各用例的事务范围

| 用例 | 事务内的原子操作 |
| --- | --- |
| 办理借书（UC-011） | 校验资格 → 创建 `Loan`（含应还日期）→ 副本置 `BORROWED` → 保存 |
| 办理还书（UC-012） | 记录归还日期 → 计算逾期与生成 `FineRecord` → 副本置 `RESERVED`（有预约）或 `AVAILABLE` → 预约置 `READY` 并设保留期 → 保存 |
| 预约分配 / 超时释放 | 预约状态变更 → 副本状态变更 → 队列重排 → 保存 |
| 删除类操作 | 状态置为逻辑删除 → 校验在途业务（校验失败则拒绝，不产生部分写入） |

### 6.3 并发控制

- 同一 `LibraryItem` 的借出采用**状态条件更新**（`UPDATE ... WHERE status = 'AVAILABLE'`）或**乐观锁版本号**，保证并发下仅一个请求成功，另一个抛 `ConcurrencyConflictError`（BR-015）。
- 预约分配与超时释放对同一 `BookTitle` 聚合串行化处理，避免队列错乱。
- 基础设施层通过 SQLAlchemy Session 实现 Unit of Work；接口层不接触 Session。

---

## 7. 业务规则的落点（constitution 第 5 条）

| 业务规则 | 归属类（领域层） | 说明 |
| --- | --- | --- |
| BR-001 读者与借阅证一对一 | `Reader`、`BorrowCard`、应用服务 `CardService` | 唯一约束由领域不变量 + 基础设施唯一索引共同保证 |
| BR-002 借阅额度与期限 | `BorrowPolicy`（策略） | 按 `ReaderCategory` 取值；`Loan.create()` 依其计算应还日期 |
| BR-003 罚款日单价 | `FineRule`（策略） | 按 `ItemType` 取值 |
| BR-004 罚款封顶 | `FineRule.capped()` | 与 `FineCalculator` 协同 |
| BR-005 超期未还禁止借书 | `LendingEligibility` | 集中校验借阅证、额度、超期三项 |
| BR-006 副本状态与可借性 | `LibraryItem`（状态机方法） | `is_available()` / `mark_*()` |
| BR-007 标题—副本结构 | `BookTitle`、`LibraryItem` 及子类 | 编目信息在标题，条码状态在副本 |
| BR-008 预约前提 | `BookTitle.has_available_item()` + `ReservationQueue.enqueue()` | 无可借副本才允许预约 |
| BR-009 FIFO 排序 | `ReservationQueue` | 按 `created_at` 升序 |
| BR-010 保留期与超时释放 | `Reservation`、`ReservationQueue` | 保留期 3 天，超时取消且不罚款 |
| BR-011 预约上限 3 | `ReservationQueue.enqueue()` | 已取消不计入 |
| BR-012 借阅证状态约束 | `BorrowCard` | `is_borrowable()` / `is_returnable()` |
| BR-013 罚款记录与状态 | `FineRecord` | 仅产生 `UNPAID`（Q7 裁决） |
| BR-014 逻辑删除 | 各实体 `deleted` 字段 + Repository 过滤 | 禁止物理删除 |
| BR-015 事务与并发 | 应用服务事务边界 + `LibraryItem` 状态条件更新 | 领域层只声明不变量 |
| BR-016 角色与数据归属 | 应用服务层权限校验（领域层提供角色信息） | 见 §4 |
| BR-017 逾期天数与金额口径 | `FineCalculator` + `Money` | 自然日、封顶、两位小数 |

**禁止落点**：Controller / Router、DTO、ORM 模型、基础设施层均不得承载上述规则。

---

## 8. 设计模式

| 模式 | 应用位置 | 解决的问题 |
| --- | --- | --- |
| **Strategy（策略）** | `BorrowPolicy`（不同读者类型的借阅规则）、`FineRule`（不同借出物类型的罚款规则） | 将易变的规则参数与算法从实体中分离；新增读者类型或借出物类型只需新增策略实例，不改流程代码（BR-002、BR-003、FR-016） |
| **Factory（工厂）** | `ReaderFactory`（按 `ReaderCategory` 创建 `StudentReader` / `TeacherReader`）、`LibraryItemFactory`（按 `ItemType` 创建 `Book` / `Magazine` / `Thesis`） | 封装分类到子类的构造逻辑，避免构造分支散落各处；保证子类与分类枚举的一致性 |
| **Repository（仓储）** | `ReaderRepository`、`BorrowCardRepository`、`BookTitleRepository`、`LibraryItemRepository`、`LoanRepository`、`ReservationRepository`、`FineRecordRepository`、`BorrowPolicyRepository`、`FineRuleRepository` | 领域层只依赖抽象接口，持久化实现可替换；隔离 ORM 与领域模型（NFR-005） |
| **Service Layer（服务层）** | `CirculationService`、`ReservationService`、`FineService` 等应用服务 | 组织用例流程、界定事务边界、集中权限校验；避免用例逻辑泄漏到 Controller 或实体 |
| **DTO（数据传输对象）** | `api/schemas/`（Pydantic 模型）、`application/dto/` | 隔离接口层与领域层，避免 ORM/实体直接暴露；请求校验与响应序列化独立演进 |
| **MVC** | Controller = FastAPI 路由；Model = Domain + Application；View = 响应 DTO / 前端 | 分离界面、控制与模型，Controller 不含业务判断（NFR-001） |
| State（状态，辅助） | `LibraryItem`、`BorrowCard`、`Reservation` 的状态字段与方法 | 将状态转换约束封装在实体内，避免外部随意赋值 |
| Value Object（辅助） | `Money`、`Barcode`、`ISBN`、`ReaderNumber`、`BorrowPeriod` | 消除基本类型偏执，保证金额与标识的语义与不变量 |
| Dependency Injection（辅助） | FastAPI `Depends` 注入服务与 Repository | 降低耦合，便于测试替换实现 |

---

## 9. 关键流程示例：办理借书（UC-011）

```
POST /loans  (librarian_id, reader_id, barcode)
   │
   ├─[Presentation] 解析 librarian_id → 角色 LIBRARIAN；校验请求参数（DTO）
   ├─[Application] CirculationService.borrow_book() 开启事务
   │     ├─ 权限校验：require_role(LIBRARIAN | SYSTEM_ADMIN)
   │     ├─ 加载 Reader、BorrowCard、LibraryItem、Loan 列表、BorrowPolicy
   │     ├─[Domain] LendingEligibility.check(...) → 不通过则抛 BusinessRuleViolation
   │     ├─[Domain] Loan.create(reader, item, policy, today) → 计算 due_date
   │     ├─[Domain] item.mark_borrowed() → 状态条件更新
   │     └─ 提交事务（Repository 保存）
   ├─[Presentation] 成功 → 200 + LoanDTO；异常 → error_handlers 映射状态码
   └─[Transaction] 任一步失败 → 回滚，Loan 与副本状态均不变
```

---

## 10. 与需求和章程的追溯

| 架构决策 | 需求 / 规则 | 章程条款 |
| --- | --- | --- |
| 五层分层与单向依赖 | NFR-001 | 第 4 条 |
| Controller 不含业务规则 | NFR-002 | 第 5 条 |
| 权限校验在应用服务层 | BR-016、NFR-003 | 第 6 条 |
| 事务边界在应用服务 | BR-015、NFR-004 | 第 4.1 条 |
| ORM 隔离、逻辑删除 | BR-014、NFR-005、NFR-006 | 第 4.2 / 4.3 条 |
| 三层测试与核心用例覆盖 | NFR-007、J27、J28 | 第 7 条 |
| 文本化 UML、追溯链 | NFR-009、NFR-012 | 第 1 / 3 条 |
| 一制品一 commit、范围收敛 | K29、K30、NFR-011 | 第 8 条 |
