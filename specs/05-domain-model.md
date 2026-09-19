# 领域模型说明（Domain Model）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/05-domain-model.md` |
| 版本 | v1（待审查） |
| 日期 | 2026-09-19 |
| 上游文档 | `specs/02-requirements.md`、`specs/03-use-cases.md` |
| 对应模型 | `specs/06-domain-class-diagram.puml`（领域类图，另行维护） |
| 约束文档 | `specs/constitution.md` |

> 本模型只描述**领域层**的概念与规则，不涉及 Controller、DTO、ORM 与数据库表（后者见 `specs/13-database-design.md`）。
> 依据 `constitution.md` 第 5 条：所有业务规则归属领域层，可被脱离 Web 框架的单元测试直接调用。

---

## 1. 建模原则

1. **领域词汇统一**：Reader、BorrowCard、BookTitle、LibraryItem、Loan、Reservation、FineRecord、BorrowPolicy、FineRule（NFR-008）。
2. **规则内聚**：借阅额度与期限、罚款计算、预约队列与状态机均为领域对象或领域服务的行为，不出现在 Controller 中（NFR-002）。
3. **逻辑删除**：实体带 `deleted` 标记与状态字段，禁止物理删除（BR-014）。
4. **金额与日期**：金额用值对象 `Money`（以分或两位小数的定点数表示，禁止浮点比较）；日期按自然日计算（BR-017）。
5. **一致性边界**：借书、还书、预约分配在同一事务内完成（BR-015），见 §5 聚合设计。

---

## 2. 领域元素总览

### 2.1 按构造型分类

| 构造型 | 元素 |
| --- | --- |
| **实体（Entity）** | `Reader`（抽象）、`StudentReader`、`TeacherReader`、`BorrowCard`、`BookTitle`、`LibraryItem`（抽象）、`Book`、`Magazine`、`Thesis`、`Loan`、`Reservation`、`FineRecord`、`Librarian`、`SystemAdmin` |
| **值对象（Value Object）** | `Money`、`Barcode`、`ISBN`、`ReaderNumber`（学号/工号）、`BorrowPeriod`、`ReaderCategory`、`CardStatus`、`ItemStatus`、`ItemType`、`Language`、`LoanStatus`、`ReservationStatus`、`FineStatus`、`Role` |
| **策略 / 规则对象（Policy）** | `BorrowPolicy`（借阅规则）、`FineRule`（罚款规则） |
| **领域服务（Domain Service）** | `FineCalculator`（超期罚款计算）、`ReservationQueue`（预约 FIFO 队列与分配）、`LendingEligibility`（借阅资格校验） |
| **仓储接口（Repository，Domain 定义 / Infrastructure 实现）** | `ReaderRepository`、`BorrowCardRepository`、`BookTitleRepository`、`LibraryItemRepository`、`LoanRepository`、`ReservationRepository`、`FineRecordRepository`、`BorrowPolicyRepository`、`FineRuleRepository` |

### 2.2 核心领域类清单

| 类 | 构造型 | 主要职责 | 关联需求 |
| --- | --- | --- | --- |
| Reader | 实体（抽象基类） | 读者身份与读者分类，持有借阅证，承载借阅与预约行为入口 | FR-001、FR-011、FR-013、FR-014 |
| StudentReader | 实体（Reader 子类） | 学生读者，分类限定为四种学生类型 | FR-001、BR-002 |
| TeacherReader | 实体（Reader 子类） | 教师读者，分类固定为 TEACHER | FR-001、BR-002 |
| BorrowCard | 实体 | 借阅证，一对一绑定读者，管理有效/挂失/冻结/注销状态 | FR-002、FR-003、BR-001、BR-012 |
| BookTitle | 实体（聚合根） | 图书标题与编目信息，管理其下馆藏副本与预约队列 | FR-006、FR-007、BR-007、BR-008 |
| LibraryItem | 实体（抽象基类） | 馆藏副本，管理可借状态与状态机 | FR-008、FR-009、BR-006 |
| Book | 实体（LibraryItem 子类） | 图书副本（中文/外文） | BR-003、BR-007 |
| Magazine | 实体（LibraryItem 子类） | 杂志副本（中文/外文），含期号 | BR-003、BR-007 |
| Thesis | 实体（LibraryItem 子类） | 论文副本，含导师/授予单位等可选元数据 | BR-007、C10 |
| Loan | 实体（聚合根） | 借阅记录，借出/应还/归还日期，逾期判定 | FR-011、FR-012、BR-005、BR-017 |
| Reservation | 实体 | 预约记录，FIFO 位次、保留期与超时取消 | FR-014、BR-008～BR-011 |
| FineRecord | 实体（聚合根） | 超期罚款记录，金额与缴纳状态 | FR-015、BR-003、BR-004、BR-013 |
| BorrowPolicy | 策略 / 规则对象 | 按读者分类给出册数上限与借阅期限 | FR-016、BR-002 |
| FineRule | 策略 / 规则对象 | 按借出物类型给出日罚金与封顶值 | FR-016、BR-003、BR-004 |
| FineCalculator | 领域服务 | 逾期天数与罚款金额计算（含封顶与两位小数） | FR-015、BR-017 |
| ReservationQueue | 领域服务 | FIFO 排序、到书分配、保留期超时释放 | FR-014、BR-009、BR-010 |
| LendingEligibility | 领域服务 | 借阅资格校验（借阅证、额度、超期） | FR-011、BR-005、BR-012 |

---

## 3. 核心领域类详述

### 3.1 Reader（读者，抽象基类）

- **构造型**：实体（抽象基类，不直接实例化）
- **职责**：表示读者身份；持有读者分类（决定借阅额度与期限）；关联借阅证；提供借阅与预约的行为入口
- **关键属性**：
  - `id: ReaderId`（系统生成，唯一）
  - `name: str`
  - `category: ReaderCategory`（枚举）
  - `reader_number: ReaderNumber`（学号/工号，业务唯一键，值对象）
  - `contact: str`
  - `registered_at: date`
  - `deleted: bool`（逻辑删除，BR-014）
- **关键方法 / 行为**：
  - `is_active() -> bool`
  - `has_valid_card() -> bool`
  - `current_loan_count(loans) -> int`
  - `has_overdue(loans, today) -> bool`
  - `can_reserve(reservations, policy) -> bool`
  - `abstract allowed_categories() -> set[ReaderCategory]`（由子类实现）
- **约束**：
  - `reader_number` 全局唯一（Q1 裁决）；
  - 一个 Reader 至多持有一张**有效**借阅证（BR-001）；
  - 禁用物理删除，仅置 `deleted = true`（BR-014）；
  - 读者仅可访问本人数据（BR-016）。
- **与其他类的关系**：
  - 泛化：`StudentReader`、`TeacherReader` 继承自 `Reader`；
  - 关联：1 : 0..1 → `BorrowCard`；1 : 0..* → `Loan`；1 : 0..* → `Reservation`；1 : 0..* → `FineRecord`；
  - 依赖：`BorrowPolicy`（按 `category` 取额度与期限）。

### 3.2 StudentReader（学生读者）

- **构造型**：实体（`Reader` 子类）
- **职责**：表示学生读者，限定读者分类为学生类目
- **关键属性**：继承 `Reader`；可增加 `grade: str | None`（年级，可选）
- **关键方法 / 行为**：`allowed_categories() = {JUNIOR_COLLEGE, UNDERGRADUATE, POSTGRADUATE, DOCTORAL}`
- **约束**：`category` 必须属于学生类目，不得为 `TEACHER`
- **与其他类的关系**：继承 `Reader`；其余关系同 `Reader`

### 3.3 TeacherReader（教师读者）

- **构造型**：实体（`Reader` 子类）
- **职责**：表示教师读者，读者分类固定为教师
- **关键属性**：继承 `Reader`；可增加 `department: str | None`
- **关键方法 / 行为**：`allowed_categories() = {TEACHER}`
- **约束**：`category` 固定为 `TEACHER`（BR-002 中教师额度 20 册 / 90 天）
- **与其他类的关系**：继承 `Reader`；其余关系同 `Reader`

### 3.4 BorrowCard（借阅证）

- **构造型**：实体
- **职责**：表示读者的借阅凭证；管理状态机（有效 / 挂失 / 冻结 / 注销）
- **关键属性**：
  - `id: CardId`
  - `card_no: str`（全局唯一，BR-001）
  - `reader_id: ReaderId`（一对一）
  - `status: CardStatus`（`ACTIVE` / `LOST` / `FROZEN` / `CANCELLED`）
  - `issued_at: date`
  - `updated_at: date`
- **关键方法 / 行为**：
  - `issue(card_no)`（办理，初始 `ACTIVE`）
  - `report_lost()` / `freeze()` / `cancel()`（注销，逻辑删除）
  - `is_borrowable() -> bool`（仅 `ACTIVE` 为 True）
  - `is_returnable() -> bool`（挂失/冻结/注销仍允许归还）
- **约束**：
  - 与 Reader 一对一，同一读者不得同时存在两张有效证（BR-001）；
  - 仅 `ACTIVE` 可借书；挂失或冻结不可借书但可还书（BR-012）；
  - 存在未还图书或有效预约时不得注销（Q2 裁决）；
  - 注销后允许重新核发新证（同一读者），无需特殊审批（UC-002 备选流 2a 裁决）；
  - 不实现「过期」状态。
- **与其他类的关系**：1 : 1 → `Reader`；被 `LendingEligibility` 依赖

### 3.5 BookTitle（图书标题）

- **构造型**：实体（聚合根）
- **职责**：承载编目信息；管理其下馆藏副本集合与预约队列；提供「是否存在可借副本」判定（预约前提）
- **关键属性**：
  - `id: TitleId`
  - `title: str`
  - `authors: str`
  - `isbn: ISBN`
  - `publisher: str | None`
  - `category_code: str | None`（分类/中图分类号）
  - `item_type: ItemType`（决定罚款规则取值，BR-003）
  - `items: list[LibraryItem]`
  - `reservations: list[Reservation]`（FIFO）
  - `deleted: bool`
- **关键方法 / 行为**：
  - `add_item(item)` / `remove_item(item)`
  - `available_items() -> list[LibraryItem]`（状态为 `AVAILABLE` 且未删除）
  - `has_available_item() -> bool`（`False` 时才允许预约，BR-008）
  - `next_reservation() -> Reservation | None`（队首）
- **约束**：
  - 编目信息挂在标题上，条码与状态挂在副本上（BR-007）；
  - 存在未删除副本时不得删除标题（Q4 裁决）；
  - 标题删除为逻辑删除，不出现于查询结果（FR-010、BR-014）；
  - 论文类型的导师/授予单位等字段可为空（C10）。
- **与其他类的关系**：1 : 0..* → `LibraryItem`；1 : 0..* → `Reservation`；被 `ReservationQueue` 依赖

### 3.6 LibraryItem（馆藏副本，抽象基类）

- **构造型**：实体（抽象基类）
- **职责**：表示一个物理馆藏件；管理可借状态机（`AVAILABLE` / `BORROWED` / `RESERVED` / `UNAVAILABLE`）
- **关键属性**：
  - `id: ItemId`
  - `barcode: Barcode`（全局唯一）
  - `location: str`（馆藏位置）
  - `status: ItemStatus`
  - `title_id: TitleId`
  - `deleted: bool`（剔旧标记）
- **关键方法 / 行为**：
  - `is_available() -> bool`（`status == AVAILABLE and not deleted`）
  - `mark_borrowed()` / `mark_available()` / `mark_reserved()` / `mark_unavailable()`
  - `abstract item_type() -> ItemType`（由子类给出具体类型）
- **约束**：
  - 仅 `AVAILABLE` 可被借阅（BR-006）；
  - 条码全局唯一（FR-008）；
  - 处于 `BORROWED` 或存在有效预约时不得删除（Q5 裁决）；
  - 状态变更必须与 Loan / Reservation 变更在同一事务内（BR-015）；
  - 并发借阅同一副本仅一个成功（状态条件更新或乐观锁，BR-015）。
- **与其他类的关系**：
  - 泛化：`Book`、`Magazine`、`Thesis` 继承自 `LibraryItem`；
  - 关联：`* : 1` → `BookTitle`；`1 : 0..1` → `Loan`（当前有效借阅）。

### 3.7 Book（图书副本）

- **构造型**：实体（`LibraryItem` 子类）
- **职责**：表示图书类馆藏副本，区分中文 / 外文
- **关键属性**：继承 `LibraryItem`；`language: Language`（`CHINESE` / `FOREIGN`）、`edition: str | None`
- **关键方法 / 行为**：`item_type() -> ItemType`（`CHINESE_BOOK` 或 `FOREIGN_BOOK`，由 `language` 决定）
- **约束**：`language` 必填，用于确定罚款日单价（BR-003：中文图书 0.2 元/天，外文图书 0.5 元/天）
- **与其他类的关系**：继承 `LibraryItem`；间接依赖 `FineRule`（经 `item_type()`）

### 3.8 Magazine（杂志副本）

- **构造型**：实体（`LibraryItem` 子类）
- **职责**：表示杂志类馆藏副本，区分中文 / 外文与期号
- **关键属性**：继承 `LibraryItem`；`language: Language`、`issue_no: str | None`（期号）
- **关键方法 / 行为**：`item_type() -> ItemType`（`CHINESE_MAGAZINE` 或 `FOREIGN_MAGAZINE`）
- **约束**：期号可为空；借出物类型不影响借阅额度与期限，仅影响罚款（BR-002、BR-003）
- **与其他类的关系**：继承 `LibraryItem`

### 3.9 Thesis（论文副本）

- **构造型**：实体（`LibraryItem` 子类）
- **职责**：表示论文类馆藏副本，承载简化的论文元数据
- **关键属性**：继承 `LibraryItem`；`advisor: str | None`（导师）、`awarding_unit: str | None`（授予单位）、`degree: str | None`
- **关键方法 / 行为**：`item_type() -> ItemType`（`THESIS`）
- **约束**：
  - 与图书共用 `LibraryItem` 抽象（BR-007）；
  - 第一阶段简化元数据，上述字段可为空，不建立复杂论文元数据模型（C10）；
  - 罚款日单价 0.5 元/天（BR-003）。
- **与其他类的关系**：继承 `LibraryItem`

### 3.10 Loan（借阅记录）

- **构造型**：实体（聚合根）
- **职责**：记录一次借阅的借出日期、应还日期与归还日期；判定逾期；驱动归还流程
- **关键属性**：
  - `id: LoanId`
  - `reader_id: ReaderId`
  - `item_id: ItemId`
  - `borrowed_at: date`
  - `due_date: date`
  - `returned_at: date | None`
  - `operator_id: LibrarianId`（经办管理员，§7.1 裁决）
  - `status: LoanStatus`（`ACTIVE` / `RETURNED`）
- **关键方法 / 行为**：
  - `create(reader, item, policy, borrow_date)` → `due_date = borrow_date + policy.loan_days`（自然日，BR-017、Q9）
  - `is_overdue(on_date) -> bool`
  - `overdue_days(return_date) -> int`（`max(0, return_date - due_date)`，BR-017）
  - `return_item(return_date, operator)` → 设置 `returned_at` 与 `status = RETURNED`
- **约束**：
  - 借阅记录永久保留（BR-014）；
  - 归还后不得重复归还（FR-012）；
  - 逾期判定按自然日，不顺延、无宽限期（Q9）；
  - 创建与归还均在事务内同步变更副本状态（BR-015）。
- **与其他类的关系**：`* : 1` → `Reader`；`* : 1` → `LibraryItem`；`1 : 0..1` → `FineRecord`；依赖 `BorrowPolicy`（期限）与 `FineCalculator`（罚款）。

### 3.11 Reservation（预约记录）

- **构造型**：实体
- **职责**：表示读者对某标题的一次预约；承载 FIFO 位次、保留期与超时取消
- **关键属性**：
  - `id: ReservationId`
  - `reader_id: ReaderId`
  - `title_id: TitleId`
  - `created_at: datetime`（队列排序依据）
  - `status: ReservationStatus`（`WAITING` / `READY` / `CANCELLED` / `FULFILLED`）
  - `ready_at: datetime | None`（到书时间）
  - `expire_at: datetime | None`（`ready_at + 3 天`）
- **关键方法 / 行为**：
  - `mark_ready(ready_time)` → `READY`，设置保留期截止（BR-010）
  - `is_expired(now) -> bool`
  - `cancel(reason)` → `CANCELLED`（超时释放，不产生罚款）
  - `fulfill()` → `FULFILLED`（读者取书/转为借阅）
- **约束**：
  - 仅当标题下不存在 `AVAILABLE` 副本时可创建（BR-008）；
  - 同一读者对该标题不得存在重复有效预约（Q6 裁决）；
  - 同一读者有效预约数上限 3，已取消的不计入（BR-011、Q6 裁决）；
  - 保留期 3 天，超期取消并释放给下一位，不产生罚款（BR-010）；
  - 队列按 `created_at` 先到先得，不设读者优先级（BR-009）；
  - 不实现读者主动取消（Q12 裁决）。
- **与其他类的关系**：`* : 1` → `Reader`；`* : 1` → `BookTitle`；由 `ReservationQueue` 统一排序与分配。

### 3.12 FineRecord（罚款记录）

- **构造型**：实体（聚合根）
- **职责**：记录一次超期罚款的金额、计费依据与缴纳状态
- **关键属性**：
  - `id: FineId`
  - `loan_id: LoanId`
  - `reader_id: ReaderId`
  - `item_type: ItemType`
  - `overdue_days: int`
  - `daily_rate: Money`
  - `amount: Money`（已应用封顶，两位小数）
  - `status: FineStatus`（`UNPAID` / `PAID`）
  - `created_at: date`
- **关键方法 / 行为**：
  - `create(loan, rule, calculator)`（由归还流程或管理员手动结算触发）
  - `is_unpaid() -> bool`
- **约束**：
  - 未超期不生成罚款记录（BR-017）；
  - 金额 = 日单价 × 逾期天数，并应用封顶 50.00 元（BR-003、BR-004）；
  - 金额以 `Money` 表示，保留两位小数（BR-017）；
  - 本迭代仅产生 `UNPAID`，不实现缴纳功能，`PAID` 留作扩展（BR-013、Q7 裁决）；
  - 未缴罚款不阻止借阅（BR-005）；
  - 罚款记录不得物理删除（BR-014）。
- **与其他类的关系**：`* : 1` → `Loan`；`* : 1` → `Reader`；依赖 `FineRule` 与 `FineCalculator`。

### 3.13 BorrowPolicy（借阅规则 / 策略对象）

- **构造型**：策略 / 规则对象（可持久化的配置实体）
- **职责**：按读者分类提供借阅册数上限与借阅期限；计算应还日期；参与借阅资格校验
- **关键属性**：
  - `category: ReaderCategory`
  - `max_books: int`
  - `loan_days: int`（`BorrowPeriod` 值对象）
- **默认取值（BR-002）**：专科生 3 / 30；本科生 5 / 30；研究生 10 / 60；博士生 15 / 60；教师 20 / 90
- **关键方法 / 行为**：
  - `limit() -> int`
  - `period() -> BorrowPeriod`
  - `due_date_from(borrow_date) -> date`
  - `within_limit(current_count) -> bool`
- **约束**：
  - 借出物类型不影响额度与期限（BR-002）；
  - 参数非负、非空；非法参数拒绝保存且原值不变（FR-016）；
  - 规则变更仅对未来借阅生效，历史记录不重算（Q11 裁决）。
- **与其他类的关系**：被 `Reader`、`Loan`、`LendingEligibility` 依赖；由 `SystemAdmin` 经 `BorrowPolicyRepository` 维护。

### 3.14 FineRule（罚款规则 / 策略对象）

- **构造型**：策略 / 规则对象（可持久化的配置实体）
- **职责**：按借出物类型提供超期日罚金标准与封顶值
- **关键属性**：
  - `item_type: ItemType`
  - `daily_rate: Money`
  - `cap: Money`（默认 50.00 元）
- **默认取值（BR-003、BR-004）**：中文图书 0.20 元/天；外文图书 0.50 元/天；中文杂志 0.10 元/天；外文杂志 0.20 元/天；论文 0.50 元/天；封顶 50.00 元
- **关键方法 / 行为**：
  - `rate() -> Money`
  - `capped(amount: Money) -> Money`（`min(amount, cap)`）
- **约束**：
  - 日单价与封顶值非负，非法参数拒绝保存（FR-016）；
  - 规则变更仅对未来结算生效（Q11 裁决）；
  - 本迭代不含遗失赔偿、损坏赔偿与预约逾期罚款（BR-004）。
- **与其他类的关系**：被 `FineCalculator`、`FineRecord` 依赖；由 `SystemAdmin` 维护。

### 3.15 FineCalculator（超期罚款计算，领域服务）

- **构造型**：领域服务
- **职责**：根据借阅记录、归还日期与罚款规则计算逾期天数与罚款金额（含封顶与两位小数）。该领域服务承担跨实体的业务规则，将规则从实体中抽离可满足 `constitution.md` 的可测试性要求（NFR-002），且避免 `Loan` 实体膨胀。
- **关键方法 / 行为**：
  - `overdue_days(loan, return_date) -> int`（自然日，`max(0, return_date - due_date)`，BR-017）
  - `calculate(loan, return_date, rule) -> Money | None`（`None` 表示无需罚款）
  - `calculate_for_reader(loans, rules) -> list[tuple[Loan, Money]]`（管理员独立结算场景，UC-015 独立启动）
- **约束**：
  - 纯函数式计算，不产生副作用，可脱离 Web 框架单测（NFR-002）；
  - 金额应用封顶后保留两位小数（BR-004、BR-017）；
  - 规则缺失时中止罚款生成并上抛配置缺失错误（UC-015 异常流）。
- **与其他类的关系**：依赖 `Loan`、`FineRule`；产出 `FineRecord`。

### 3.16 ReservationQueue（预约队列，领域服务）

- **构造型**：领域服务
- **职责**：维护某标题下预约的 FIFO 排序；到书时分配给队首；保留期超时后取消并释放给下一位。该领域服务承担跨实体的业务规则，将规则从实体中抽离可满足 `constitution.md` 的可测试性要求（NFR-002），且避免 `BookTitle` 实体膨胀。
- **关键方法 / 行为**：
  - `enqueue(title, reader, now) -> Reservation`（校验 BR-008、BR-011、Q6）
  - `next_in_line(title) -> Reservation | None`（按 `created_at` 升序，BR-009）
  - `allocate(item, now) -> Reservation | None`（副本置 `RESERVED`，预约置 `READY` 并设置 3 天保留期，BR-010）
  - `release_expired(title, now) -> list[Reservation]`（超时取消，不产生罚款，BR-010）
- **约束**：
  - FIFO，不设读者优先级（BR-009）；
  - 分配与释放必须与副本状态变更在同一事务内（BR-015）；
  - 有效预约上限 3，已取消不计入（BR-011、Q6 裁决）。
- **与其他类的关系**：操作 `BookTitle`、`Reservation`、`LibraryItem`。

### 3.17 LendingEligibility（借阅资格校验，领域服务）

- **构造型**：领域服务
- **职责**：在借书用例中集中校验借阅证状态、借阅额度与超期未还三项前置条件。该领域服务承担跨实体的业务规则，将规则从实体中抽离可满足 `constitution.md` 的可测试性要求（NFR-002），且避免 `Loan` / `BookTitle` 实体膨胀。
- **关键方法 / 行为**：
  - `check(reader, card, loans, policy, today) -> EligibilityResult(allowed: bool, reason: str | None)`
  - 校验顺序：`card.is_borrowable()` → `policy.within_limit(count)` → `not reader.has_overdue(loans, today)`
- **约束**：
  - 借阅证非 `ACTIVE` → 拒绝（BR-012）；
  - 达额度上限 → 拒绝并返回当前值与上限（BR-002）；
  - 存在超期未还 → 拒绝（BR-005）；
  - 未缴罚款不参与判定（BR-005）。
- **与其他类的关系**：依赖 `Reader`、`BorrowCard`、`Loan`、`BorrowPolicy`。

### 3.18 Librarian / SystemAdmin（管理员实体）

- **构造型**：实体
- **职责**：表示经办业务的图书管理员与系统管理员；携带角色值用于权限校验
- **关键属性**：
  - `id`（`LibrarianId` / `AdminId`）
  - `name`、`staff_no`（工号，业务唯一键，Q1 裁决）
  - `role: Role`（`LIBRARIAN` / `SYSTEM_ADMIN`，静态判定，BR-016）
  - `deleted: bool`（逻辑删除，BR-014）
- **关键方法 / 行为**：`is_active() -> bool`、`has_role(role) -> bool`
- **约束**：
  - 工号唯一（Q1 裁决）；
  - 删除为逻辑删除，其经办的历史借阅记录保留且不交接（Q3 裁决）；
  - 角色固定三种，不实现可配置权限点（BR-016、G20）；
  - 权限校验在应用服务层执行，本实体仅提供角色信息（G21、BR-016）。
- **与其他类的关系**：`1 : 0..*` → `Loan`（经办）；`SystemAdmin` 维护 `BorrowPolicy`、`FineRule`、`BorrowCard`。

---

## 4. 值对象与枚举

| 元素 | 类别 | 取值 / 说明 |
| --- | --- | --- |
| `Money` | 值对象 | `amount`（两位小数或最小货币单位）+ 币种 CNY；禁止浮点比较（BR-017） |
| `Barcode` | 值对象 | 馆藏副本条码，全局唯一（FR-008） |
| `ISBN` | 值对象 | 标题编目用，可为空（论文类） |
| `ReaderNumber` | 值对象 | 学号/工号，业务唯一键（Q1 裁决） |
| `BorrowPeriod` | 值对象 | 借阅期限天数（BR-002） |
| `ReaderCategory` | 枚举 | `JUNIOR_COLLEGE`、`UNDERGRADUATE`、`POSTGRADUATE`、`DOCTORAL`、`TEACHER` |
| `CardStatus` | 枚举 | `ACTIVE`、`LOST`、`FROZEN`、`CANCELLED`（无「过期」，BR-012） |
| `ItemStatus` | 枚举 | `AVAILABLE`、`BORROWED`、`RESERVED`、`UNAVAILABLE`（BR-006） |
| `ItemType` | 枚举 | `CHINESE_BOOK`、`FOREIGN_BOOK`、`CHINESE_MAGAZINE`、`FOREIGN_MAGAZINE`、`THESIS` |
| `Language` | 枚举 | `CHINESE`、`FOREIGN`（决定 Book/Magazine 的 `ItemType`） |
| `LoanStatus` | 枚举 | `ACTIVE`、`RETURNED` |
| `ReservationStatus` | 枚举 | `WAITING`、`READY`、`CANCELLED`、`FULFILLED` |
| `FineStatus` | 枚举 | `UNPAID`、`PAID`（本迭代仅产生 `UNPAID`，Q7 裁决） |
| `Role` | 枚举 | `READER`、`LIBRARIAN`、`SYSTEM_ADMIN`（BR-016） |

---

## 5. 聚合与一致性边界

| 聚合根 | 聚合内元素 | 一致性需求 | 依据 |
| --- | --- | --- | --- |
| `BookTitle` | `LibraryItem` 集合、`Reservation` 队列 | 「是否存在可借副本」（预约前提）与「FIFO 分配」必须基于同一时刻的一致视图 | BR-008、BR-009、BR-015 |
| `Loan` | `Loan` 自身（引用 `reader_id`、`item_id`） | 创建/归还与副本状态变更同事务；并发借阅同一副本仅一个成功 | BR-015 |
| `Reservation` | `Reservation` 自身 | 队列排序与保留期状态由 `ReservationQueue` 在 `BookTitle` 事务内变更 | BR-009、BR-010、BR-015 |
| `FineRecord` | `FineRecord` 自身 | 与归还事务同生共死，不得产生孤立罚款记录 | BR-013、BR-015 |
| `Reader` | `Reader`、`BorrowCard` | 一对一强关联且状态联动（注销后不可借） | BR-001、BR-012 |

**BorrowCard 归属说明（人工审查裁决）**：`BorrowCard` 与 `Reader` 为一对一强关联且状态联动，将其归入 `Reader` 聚合可确保跨实体状态（如读者注销时借阅证同步失效）在同事务内完成，简化事务边界。

**并发控制**：同一 `LibraryItem` 的借出采用状态条件更新（`UPDATE ... WHERE status = AVAILABLE`）或乐观锁版本号，保证并发下仅一个请求成功（BR-015、NFR-004）。

---

## 6. 关键状态机

### 6.1 馆藏副本状态机（`ItemStatus`，BR-006）

```
AVAILABLE --借出--> BORROWED --归还(无预约)--> AVAILABLE
                              --归还(有预约)--> RESERVED --读者取书--> BORROWED
                                                        --保留期超时--> AVAILABLE
任意状态 --删除/剔旧--> UNAVAILABLE（终态）
```

### 6.2 借阅证状态机（`CardStatus`，BR-012）

```
(办理) --> ACTIVE --挂失--> LOST --恢复--> ACTIVE
        ACTIVE --冻结--> FROZEN --解冻--> ACTIVE
        ACTIVE/LOST/FROZEN --注销--> CANCELLED（终态）
```

### 6.3 预约状态机（`ReservationStatus`，BR-010）

```
(创建) --> WAITING --到书分配--> READY --取书--> FULFILLED
                   READY --保留期超时--> CANCELLED
                   WAITING --重复/异常--> CANCELLED
```

### 6.4 罚款状态机（`FineStatus`，BR-013、Q7）

```
(归还结算) --> UNPAID  ※本迭代终态，PAID 留作未来扩展
```

---

## 7. 继承与分类关系说明

| 泛化 / 分类 | 父类 | 子类 | 设计理由 |
| --- | --- | --- | --- |
| 读者分类 | `Reader`（抽象） | `StudentReader`、`TeacherReader` | 学生与教师为 Reader 的子类型而非顶层参与者（A1）；子类通过 `allowed_categories()` 约束分类取值，借阅额度仍由 `BorrowPolicy` 按 `ReaderCategory` 决定，避免把额度硬编码进子类 |
| 借出物分类 | `LibraryItem`（抽象） | `Book`、`Magazine`、`Thesis` | 三类共享条码、状态与馆藏位置（C8）；论文与图书共用副本抽象并可设子类（BR-007）；`item_type()` 由子类给出，供 `FineRule` 按类型取日单价 |
| 语种维度 | —— | `Book.language`、`Magazine.language` | 「中文/外文」是属性维度而非类型层级：若用继承会产生 4 个图书类，故以 `Language` 属性 + `ItemType` 枚举表达 5 种借出物类型（BR-003） |

---

## 8. 追溯矩阵（领域类 → 业务规则 → 需求）

| 领域类 | 业务规则 | 需求 |
| --- | --- | --- |
| Reader / StudentReader / TeacherReader | BR-002、BR-014、BR-016 | FR-001 |
| BorrowCard | BR-001、BR-012、BR-014 | FR-002、FR-003 |
| BookTitle | BR-007、BR-008、BR-014 | FR-006、FR-007、FR-010 |
| LibraryItem / Book / Magazine / Thesis | BR-003、BR-006、BR-007、BR-014、BR-015 | FR-008、FR-009 |
| Loan | BR-002、BR-005、BR-012、BR-015、BR-017 | FR-011、FR-012 |
| Reservation | BR-008、BR-009、BR-010、BR-011、BR-012 | FR-014 |
| FineRecord | BR-003、BR-004、BR-005、BR-013、BR-017 | FR-015 |
| BorrowPolicy | BR-002 | FR-016 |
| FineRule | BR-003、BR-004 | FR-016 |
| FineCalculator | BR-003、BR-004、BR-017 | FR-015 |
| ReservationQueue | BR-008、BR-009、BR-010、BR-011、BR-015 | FR-012、FR-014 |
| LendingEligibility | BR-002、BR-005、BR-012 | FR-011 |
| Librarian / SystemAdmin | BR-014、BR-016 | FR-004、FR-005、FR-011、FR-012 |
