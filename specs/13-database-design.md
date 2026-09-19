# 数据库设计说明（Database Design）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/13-database-design.md` |
| 版本 | v1（已审查） |
| 日期 | 2026-09-19 |
| 上游文档 | `specs/05-domain-model.md`、`specs/07-architecture.md` |
| 约束文档 | `specs/constitution.md` |
| 技术栈 | SQLite + SQLAlchemy（Q10 裁决、NFR-005） |

> 本文只描述**持久化模型**（ORM 模型与表结构）；领域模型见 `specs/05-domain-model.md`，映射规则见 §7。
> 金额一律以**分（INTEGER）**存储，避免浮点误差（BR-017）；日期以 ISO-8601 文本存储。

---

## 1. 需要持久化的领域类

| 领域类 | 构造型 | 是否持久化 | 目标表 |
| --- | --- | --- | --- |
| `Reader` / `StudentReader` / `TeacherReader` | 实体（含继承） | 是 | `readers` |
| `BorrowCard` | 实体 | 是 | `borrow_cards` |
| `Librarian` | 实体 | 是 | `librarians` |
| `SystemAdmin` | 实体 | 是 | `system_admins` |
| `BookTitle` | 实体（聚合根） | 是 | `book_titles` |
| `LibraryItem` / `Book` / `Magazine` / `Thesis` | 实体（含继承） | 是 | `library_items` |
| `Loan` | 实体（聚合根） | 是 | `loans` |
| `Reservation` | 实体 | 是 | `reservations` |
| `BorrowPolicy` | 策略对象（可配置） | 是 | `borrow_policies` |
| `FineRule` | 策略对象（可配置） | 是 | `fine_rules` |
| `FineRecord` | 实体（聚合根） | 是 | `fine_records` |
| `Money`、`Barcode`、`ISBN`、`ReaderNumber`、`BorrowPeriod` | 值对象 | 否（内嵌为列） | —— |
| 各类枚举 | 枚举 | 否（存为文本列 + CHECK） | —— |
| `FineCalculator`、`ReservationQueue`、`LendingEligibility` | 领域服务 | 否（无状态） | —— |

---

## 2. 表结构

> 类型说明：SQLite 亲和类型。`INTEGER`（含布尔 0/1 与金额分）、`TEXT`（文本、枚举、ISO-8601 日期时间）、`REAL` 不使用。
> 所有表均含 `version INTEGER NOT NULL DEFAULT 0`（乐观锁）与逻辑删除标记（见 §6）。

### 2.1 readers（读者）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK（自增） | | | | 读者标识 |
| `reader_no` | TEXT | NOT NULL | | | UNIQUE | | 学号/工号，业务唯一键（Q1 裁决） |
| `name` | TEXT | NOT NULL | | | | | 姓名 |
| `reader_category` | TEXT | NOT NULL | | | | | 读者分类，兼**继承判别列**：`JUNIOR_COLLEGE` / `UNDERGRADUATE` / `POSTGRADUATE` / `DOCTORAL` / `TEACHER`（CHECK 约束） |
| `contact` | TEXT | NULL | | | | | 联系方式 |
| `grade` | TEXT | NULL | | | | | 年级，仅 `StudentReader` 使用 |
| `department` | TEXT | NULL | | | | | 院系/单位，仅 `TeacherReader` 使用 |
| `registered_at` | TEXT | NOT NULL | | | | | 注册日期（ISO-8601） |
| `deleted` | INTEGER | NOT NULL | | | | 0 | 逻辑删除标记（BR-014） |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

### 2.2 borrow_cards（借阅证）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 借阅证标识 |
| `card_no` | TEXT | NOT NULL | | | UNIQUE | | 借阅证号，全局唯一（BR-001） |
| `reader_id` | INTEGER | NOT NULL | | FK → `readers.id` | 见 §5.2 部分唯一索引 | | 一对一所属读者 |
| `status` | TEXT | NOT NULL | | | | `ACTIVE` | `ACTIVE` / `LOST` / `FROZEN` / `CANCELLED`（BR-012，CHECK 约束） |
| `issued_at` | TEXT | NOT NULL | | | | | 办理日期 |
| `updated_at` | TEXT | NOT NULL | | | | | 状态变更时间 |
| `deleted` | INTEGER | NOT NULL | | | | 0 | 逻辑删除标记（BR-014） |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

### 2.3 librarians（图书管理员）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 管理员标识 |
| `staff_no` | TEXT | NOT NULL | | | UNIQUE | | 工号，业务唯一键（Q1 裁决） |
| `name` | TEXT | NOT NULL | | | | | 姓名 |
| `role` | TEXT | NOT NULL | | | | `LIBRARIAN` | 角色，固定值（BR-016） |
| `created_at` | TEXT | NOT NULL | | | | | 创建时间 |
| `deleted` | INTEGER | NOT NULL | | | | 0 | 逻辑删除标记（BR-014、Q3 裁决：保留历史不交接） |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

### 2.4 system_admins（系统管理员）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 管理员标识 |
| `staff_no` | TEXT | NOT NULL | | | UNIQUE | | 工号，业务唯一键 |
| `name` | TEXT | NOT NULL | | | | | 姓名 |
| `role` | TEXT | NOT NULL | | | | `SYSTEM_ADMIN` | 角色，固定值（BR-016） |
| `created_at` | TEXT | NOT NULL | | | | | 创建时间 |
| `deleted` | INTEGER | NOT NULL | | | | 0 | 逻辑删除标记 |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

> 说明：`librarians` 与 `system_admins` 采用**分表**而非统一的 `accounts` 表，原因是两类账号的创建与删除用例互相独立（FR-004/005 仅 `SYSTEM_ADMIN` 可操作），且本迭代只需静态角色判定；若未来引入统一认证，可重构为 `accounts` + `role` 单表（需走章程变更流程）。

### 2.5 book_titles（图书标题）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 标题标识 |
| `title` | TEXT | NOT NULL | | | | | 书名/题名 |
| `authors` | TEXT | NULL | | | | | 作者 |
| `isbn` | TEXT | NULL | | | 见 §5（普通索引，可重复） | | ISBN，论文类可为空 |
| `publisher` | TEXT | NULL | | | | | 出版社，论文类可为空 |
| `category_code` | TEXT | NULL | | | | | 分类/中图分类号 |
| `item_type` | TEXT | NOT NULL | | | | | 借出物类型（决定罚款规则取值）：`CHINESE_BOOK` / `FOREIGN_BOOK` / `CHINESE_MAGAZINE` / `FOREIGN_MAGAZINE` / `THESIS`（CHECK 约束） |
| `created_at` | TEXT | NOT NULL | | | | | 创建时间 |
| `deleted` | INTEGER | NOT NULL | | | | 0 | 逻辑删除标记（BR-014，Q4 裁决：存在副本时拒绝删除） |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

### 2.6 library_items（馆藏副本）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 副本标识 |
| `barcode` | TEXT | NOT NULL | | | UNIQUE | | 条码，全局唯一（FR-008） |
| `title_id` | INTEGER | NOT NULL | | FK → `book_titles.id` | | | 所属标题（BR-007） |
| `item_type` | TEXT | NOT NULL | | | | | **继承判别列**：同 `book_titles.item_type` 取值（CHECK 约束） |
| `status` | TEXT | NOT NULL | | | | `AVAILABLE` | `AVAILABLE` / `BORROWED` / `RESERVED` / `UNAVAILABLE`（BR-006，CHECK 约束） |
| `location` | TEXT | NULL | | | | | 馆藏位置 |
| `language` | TEXT | NULL | | | | | 语种：`CHINESE` / `FOREIGN`，仅 `Book` / `Magazine` 使用 |
| `edition` | TEXT | NULL | | | | | 版次，仅 `Book` 使用 |
| `issue_no` | TEXT | NULL | | | | | 期号，仅 `Magazine` 使用 |
| `advisor` | TEXT | NULL | | | | | 导师，仅 `Thesis` 使用（C10，可空） |
| `awarding_unit` | TEXT | NULL | | | | | 授予单位，仅 `Thesis` 使用（可空） |
| `degree` | TEXT | NULL | | | | | 学位类型，仅 `Thesis` 使用（可空） |
| `deleted` | INTEGER | NOT NULL | | | | 0 | 逻辑删除标记（剔旧，Q5 裁决） |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号，用于并发借阅（BR-015） |

### 2.7 loans（借阅记录）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 借阅记录标识 |
| `reader_id` | INTEGER | NOT NULL | | FK → `readers.id` | | | 借阅读者 |
| `item_id` | INTEGER | NOT NULL | | FK → `library_items.id` | 见 §5.3（部分唯一索引） | | 借阅副本 |
| `borrowed_at` | TEXT | NOT NULL | | | | | 借出日期 |
| `due_date` | TEXT | NOT NULL | | | | | 应还日期 = 借出日期 + 借阅期限（自然日，BR-017、Q9） |
| `returned_at` | TEXT | NULL | | | | NULL | 归还日期，NULL 表示未归还 |
| `status` | TEXT | NOT NULL | | | | `ACTIVE` | `ACTIVE` / `RETURNED`（CHECK 约束） |
| `operator_id` | INTEGER | NOT NULL | | 无外键（逻辑引用） | | | 经办管理员（§7.1 裁决：读者不得自行发起）。**`operator_id` 为逻辑引用，具体关联表由 `operator_role` 决定：`LIBRARIAN` 时指向 `librarians.id`，`SYSTEM_ADMIN` 时指向 `system_admins.id`。因 SQLite 不支持多态外键，故不建立物理外键，由应用层保证引用完整性。** |
| `operator_role` | TEXT | NOT NULL | | | | `LIBRARIAN` | 经办人角色：`LIBRARIAN` / `SYSTEM_ADMIN`（CHECK 约束） |
| `created_at` | TEXT | NOT NULL | | | | | 记录创建时间 |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

> `loans` 永久保留，不得物理删除（BR-014）。

### 2.8 reservations（预约记录）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 预约标识 |
| `reader_id` | INTEGER | NOT NULL | | FK → `readers.id` | 见 §5.4（部分唯一索引） | | 预约读者 |
| `title_id` | INTEGER | NOT NULL | | FK → `book_titles.id` | 同上 | | 预约标题（预约针对标题，BR-006） |
| `created_at` | TEXT | NOT NULL | | | | | 创建时间，FIFO 排序依据（BR-009） |
| `status` | TEXT | NOT NULL | | | | `WAITING` | `WAITING` / `READY` / `CANCELLED` / `FULFILLED`（CHECK 约束） |
| `ready_at` | TEXT | NULL | | | | NULL | 到书时间（分配后写入） |
| `expire_at` | TEXT | NULL | | | | NULL | 保留期截止 = `ready_at` + 3 天（BR-010） |
| `version` | INTEGER | NOT NULL | | | | 0 | 乐观锁版本号 |

### 2.9 borrow_policies（借阅规则）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 规则标识 |
| `category` | TEXT | NOT NULL | | | UNIQUE | | 读者分类（BR-002），与 `readers.reader_category` 同枚举 |
| `max_books` | INTEGER | NOT NULL | | | | | 借阅册数上限（BR-002） |
| `loan_days` | INTEGER | NOT NULL | | | | | 借阅期限天数（BR-002） |
| `updated_at` | TEXT | NOT NULL | | | | | 最后更新时间（Q11：仅对未来借阅生效） |

**种子数据（BR-002）**：专科生 3 / 30，本科生 5 / 30，研究生 10 / 60，博士生 15 / 60，教师 20 / 90。

### 2.10 fine_rules（罚款规则）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 规则标识 |
| `item_type` | TEXT | NOT NULL | | | UNIQUE | | 借出物类型（BR-003） |
| `daily_rate_cents` | INTEGER | NOT NULL | | | | | 日罚金（单位：分） |
| `cap_cents` | INTEGER | NOT NULL | | | 5000 | 5000 | 单笔罚款封顶（分），默认 50.00 元（BR-004） |
| `updated_at` | TEXT | NOT NULL | | | | | 最后更新时间 |

**种子数据（BR-003）**：中文图书 20、外文图书 50、中文杂志 10、外文杂志 20、论文 50（分/天）。

### 2.11 fine_records（罚款记录）

| 字段 | 类型 | 是否为空 | 主键 | 外键 | 唯一约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `id` | INTEGER | NOT NULL | PK | | | | 罚款记录标识 |
| `loan_id` | INTEGER | NOT NULL | | FK → `loans.id` | | | 关联借阅记录 |
| `reader_id` | INTEGER | NOT NULL | | FK → `readers.id` | | | 关联读者 |
| `item_type` | TEXT | NOT NULL | | | | | 借出物类型（冗余存储，保留计费依据） |
| `overdue_days` | INTEGER | NOT NULL | | | | | 逾期天数（自然日，BR-017） |
| `daily_rate_cents` | INTEGER | NOT NULL | | | | | 计费时日单价快照（单位：分） |
| `amount_cents` | INTEGER | NOT NULL | | | | | 罚款金额（分），已应用封顶（BR-004） |
| `status` | TEXT | NOT NULL | | | | `UNPAID` | `UNPAID` / `PAID`（CHECK 约束）；本迭代仅产生 `UNPAID`（Q7 裁决） |
| `created_at` | TEXT | NOT NULL | | | | | 生成时间 |

---

## 3. 表关系汇总

| 关系 | 基数 | 外键 | 约束说明 |
| --- | --- | --- | --- |
| readers → borrow_cards | 1 : 0..1 | `borrow_cards.reader_id` | 有效证唯一（部分唯一索引，§5.2） |
| readers → loans | 1 : 0..* | `loans.reader_id` | 不级联删除 |
| readers → reservations | 1 : 0..* | `reservations.reader_id` | 不级联删除 |
| readers → fine_records | 1 : 0..* | `fine_records.reader_id` | 不级联删除 |
| book_titles → library_items | 1 : 0..* | `library_items.title_id` | 不级联删除；存在未删除副本时禁止删除标题（Q4） |
| book_titles → reservations | 1 : 0..* | `reservations.title_id` | FIFO 队列按 `created_at` |
| library_items → loans | 1 : 0..1（在借） | `loans.item_id` | 同一副本仅一条 `ACTIVE` 借阅（部分唯一索引，§5.3） |
| librarians → loans | 1 : 0..* | 无外键（逻辑关联：`loans.operator_id` + `operator_role = 'LIBRARIAN'`） | 经办人；逻辑删除后历史保留（Q3）；引用完整性由应用层保证 |
| system_admins → loans | 1 : 0..* | 无外键（逻辑关联：`loans.operator_id` + `operator_role = 'SYSTEM_ADMIN'`） | 系统管理员亦可经办借还（FR-011/012）；引用完整性由应用层保证 |
| loans → fine_records | 1 : 0..1 | `fine_records.loan_id` | 随归还事务生成 |
| borrow_policies ↔ readers.category | 逻辑关联 | 无外键 | 按分类匹配 |
| fine_rules ↔ library_items.item_type | 逻辑关联 | 无外键 | 按类型匹配 |

**外键行为**：物理外键一律 `ON DELETE RESTRICT`（或不定义级联），因全系统采用逻辑删除（BR-014），不存在物理级联删除需求；`loans.operator_id` 因经办人可为 `LIBRARIAN` 或 `SYSTEM_ADMIN`（FR-011/012），为多态逻辑引用，不建立物理外键。

---

## 4. 索引设计

| 索引 | 表 | 字段 | 类型 | 目的 |
| --- | --- | --- | --- | --- |
| `pk_*` | 全部 | `id` | 主键（隐式） | 行标识 |
| `uq_readers_reader_no` | readers | `reader_no` | UNIQUE | 学号/工号唯一（Q1） |
| `idx_readers_category` | readers | `reader_category` | 普通 | 按分类查询统计 |
| `uq_cards_card_no` | borrow_cards | `card_no` | UNIQUE | 借阅证号唯一（BR-001） |
| `uq_cards_active_reader` | borrow_cards | `reader_id` | **部分 UNIQUE**（`WHERE deleted = 0 AND status <> 'CANCELLED'`） | 保证一人至多一张有效证，同时允许注销后重新办证（UC-002 2a） |
| `idx_cards_reader` | borrow_cards | `reader_id` | 普通 | 按读者查询借阅证 |
| `uq_librarians_staff_no` | librarians | `staff_no` | UNIQUE | 工号唯一 |
| `uq_admins_staff_no` | system_admins | `staff_no` | UNIQUE | 工号唯一 |
| `idx_titles_isbn` | book_titles | `isbn` | 普通 | ISBN 查询 |
| `idx_titles_deleted` | book_titles | `deleted` | 普通 | 过滤已删除标题 |
| `uq_items_barcode` | library_items | `barcode` | UNIQUE | 条码唯一（FR-008） |
| `idx_items_title_status` | library_items | `title_id, status` | 普通（复合） | 判定「是否存在可借副本」（BR-008）与统计可借数量 |
| `idx_items_status` | library_items | `status` | 普通 | 按状态检索 |
| `idx_loans_reader_status` | loans | `reader_id, status` | 普通（复合） | 查询在借数量与超期未还（BR-002、BR-005） |
| `uq_loans_active_item` | loans | `item_id` | **部分 UNIQUE**（`WHERE status = 'ACTIVE'`） | 并发一致性：同一副本只能有一条在借记录（BR-015） |
| `idx_loans_due_date` | loans | `due_date` | 普通 | 逾期检索 |
| `idx_reservations_queue` | reservations | `title_id, status, created_at` | 普通（复合） | FIFO 队列排序与队首选取（BR-009） |
| `uq_reservations_active` | reservations | `reader_id, title_id` | **部分 UNIQUE**（`WHERE status IN ('WAITING','READY')`） | 防止重复有效预约（Q6） |
| `idx_reservations_reader` | reservations | `reader_id, status` | 普通（复合） | 统计有效预约数（上限 3，BR-011） |
| `uq_policies_category` | borrow_policies | `category` | UNIQUE | 每分类一条规则 |
| `uq_fine_rules_item_type` | fine_rules | `item_type` | UNIQUE | 每类型一条规则 |
| `idx_fine_records_reader` | fine_records | `reader_id, status` | 普通（复合） | 查询未缴罚款 |
| `idx_fine_records_loan` | fine_records | `loan_id` | 普通 | 按借阅记录查罚款 |

SQLite 支持**部分索引**（partial index），上述三条业务唯一性约束均以此实现，避免与「注销后可重新办证」「已取消预约不计入」等规则冲突。

---

## 5. 关键约束的 DDL 示例

### 5.1 枚举 CHECK 约束（示例）

```sql
CREATE TABLE library_items (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    barcode          TEXT    NOT NULL,
    title_id         INTEGER NOT NULL REFERENCES book_titles(id),
    item_type        TEXT    NOT NULL
        CHECK (item_type IN ('CHINESE_BOOK','FOREIGN_BOOK','CHINESE_MAGAZINE','FOREIGN_MAGAZINE','THESIS')),
    status           TEXT    NOT NULL DEFAULT 'AVAILABLE'
        CHECK (status IN ('AVAILABLE','BORROWED','RESERVED','UNAVAILABLE')),
    location         TEXT,
    language         TEXT    CHECK (language IN ('CHINESE','FOREIGN') OR language IS NULL),
    edition          TEXT,
    issue_no         TEXT,
    advisor          TEXT,
    awarding_unit    TEXT,
    degree           TEXT,
    deleted          INTEGER NOT NULL DEFAULT 0,
    version          INTEGER NOT NULL DEFAULT 0
);
```

### 5.2 借阅证「一人一有效证」

```sql
CREATE UNIQUE INDEX uq_cards_active_reader
    ON borrow_cards(reader_id)
    WHERE deleted = 0 AND status <> 'CANCELLED';
```

### 5.3 并发借阅唯一性（BR-015）

```sql
CREATE UNIQUE INDEX uq_loans_active_item
    ON loans(item_id)
    WHERE status = 'ACTIVE';
```

配合状态条件更新：

```sql
UPDATE library_items
   SET status = 'BORROWED', version = version + 1
 WHERE id = :item_id AND status = 'AVAILABLE' AND version = :expected_version;
-- 影响行数为 0 时抛 ConcurrencyConflictError
```

### 5.4 防止重复有效预约（Q6 裁决）

```sql
CREATE UNIQUE INDEX uq_reservations_active
    ON reservations(reader_id, title_id)
    WHERE status IN ('WAITING','READY');
```

---

## 6. 逻辑删除与并发控制

- **逻辑删除**：`readers`、`borrow_cards`、`librarians`、`system_admins`、`book_titles`、`library_items` 均含 `deleted` 字段；查询默认附加 `deleted = 0`，由 Repository 统一过滤（BR-014）。
- **历史保留**：`loans`、`fine_records` 无 `deleted` 字段，永久保留（BR-014）。
- **并发控制**：`library_items.version` 与 `loans.version` 支持乐观锁；核心场景（借书）使用状态条件更新 + 部分唯一索引双重保障（BR-015、NFR-004）。
- **事务**：由应用服务层通过 SQLAlchemy Session 管理；建议开启 WAL 模式提升并发读性能。

---

## 7. 领域继承到关系模型的映射策略

### 7.1 候选策略对比

| 策略 | 做法 | 优点 | 缺点 |
| --- | --- | --- | --- |
| **单表继承（STI / Single Table Inheritance）** | 父类与所有子类共用一张表，用判别列区分子类，子类专属列可空 | 查询无需联接、实现简单、教学清晰 | 存在可空列；约束需依赖 CHECK 表达 |
| 每类一表（JTI / Joined Table） | 父类表 + 每个子类一张扩展表，读取时 JOIN | 无冗余可空列，结构规范 | 查询复杂、写入需多表，教学成本上升 |
| 每具体类一表（TPC） | 每个子类一张完整表 | 子类独立 | 父类共性字段重复，跨类型查询需 UNION |

### 7.2 本项目选择：单表继承（STI）

| 继承层次 | 表 | 判别列 | 子类专属列 |
| --- | --- | --- | --- |
| `Reader` ← `StudentReader` / `TeacherReader` | `readers` | `reader_category`（`TEACHER` → `TeacherReader`；其余四值 → `StudentReader`） | `grade`（学生）、`department`（教师），均可空 |
| `LibraryItem` ← `Book` / `Magazine` / `Thesis` | `library_items` | `item_type`（`*_BOOK` → `Book`；`*_MAGAZINE` → `Magazine`；`THESIS` → `Thesis`） | `language`/`edition`（Book）、`issue_no`（Magazine）、`advisor`/`awarding_unit`/`degree`（Thesis），均可空 |

**选择理由**：

1. 子类仅增加少量可选属性，STI 的可空列代价很低（教学复杂度优先，K29）；
2. 「是否存在可借副本」「按类型取罚款规则」等高频查询无需 JOIN（BR-008、BR-003）；
3. 判别列本身即为业务字段（`reader_category`、`item_type`），不引入额外的 ` discriminator` 冗余列；
4. 与策略模式配合：规则由 `BorrowPolicy` / `FineRule` 按判别列取值，子类不承担规则差异（避免为每种子类建表）。

### 7.3 映射职责（Mapper）

- ORM 模型 ↔ 领域实体的转换由 Infrastructure 层 `mappers/` 完成，领域层不感知表结构与判别列；
- 读取时由 **`ReaderFactory` / `LibraryItemFactory`** 依据判别列构造正确的子类实例（架构 §8 Factory 模式）；
- 写入时由 Mapper 将子类类型写回判别列，并将无关子类列置 `NULL`；
- 判别列取值合法性由数据库 CHECK 约束与领域枚举双重保证。

---

## 8. 追溯（表 → 领域类 → 业务规则）

| 表 | 领域类 | 关键业务规则 |
| --- | --- | --- |
| `readers` | Reader / StudentReader / TeacherReader | BR-002、BR-014、BR-016 |
| `borrow_cards` | BorrowCard | BR-001、BR-012、BR-014 |
| `librarians` / `system_admins` | Librarian / SystemAdmin | BR-014、BR-016 |
| `book_titles` | BookTitle | BR-007、BR-008、BR-014 |
| `library_items` | LibraryItem / Book / Magazine / Thesis | BR-003、BR-006、BR-007、BR-015 |
| `loans` | Loan | BR-002、BR-005、BR-015、BR-017 |
| `reservations` | Reservation | BR-008～BR-011 |
| `borrow_policies` | BorrowPolicy | BR-002 |
| `fine_rules` | FineRule | BR-003、BR-004 |
| `fine_records` | FineRecord | BR-003、BR-004、BR-013、BR-017 |
