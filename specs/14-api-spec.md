# 接口规格说明（API Specification）

| 项 | 内容 |
| --- | --- |
| 文档编号 | `specs/14-api-spec.md` |
| 版本 | v1（新建，待审查） |
| 日期 | 2026-10-02 |
| 上游文档 | `specs/02-requirements.md`、`specs/03-use-cases.md`、`specs/09-design-model.md`、`specs/13-database-design.md` |
| 约束文档 | `specs/constitution.md` |
| 技术形态 | Web 实现，采用 **REST API**（技术栈：Python 3.10+ / FastAPI / SQLAlchemy / SQLite，NFR-005） |

> 本文件以 `specs/09-design-model.md` 的模块划分（`api/routers/*` 为 Controller、`application/*_service.py` 为应用服务）为基础，给出每个接口的方法、路径、请求参数、响应结果、权限要求、成功场景与失败场景。每个接口的「应用服务方法签名」列于末尾附录，便于实现与测试追溯。

---

## 1. 通用约定

> **API 范围**：本迭代 API 仅覆盖核心用例（注册、办证、查询图书、借书、还书、查询借阅、预约、添加标题、添加副本、维护规则、查询/结算罚款）；删除类接口（FR-003/005/007/009）暂不实现，将在后续迭代补充。

### 1.1 基础路径与协议

- 基础路径（Base URL）：`/api/v1`
- 传输协议：HTTP/JSON；请求体 `Content-Type: application/json`；响应体 `application/json`。
- 所有写操作返回 `2xx`，业务校验失败返回 `4xx`，未预期的内部错误返回 `5xx`。

### 1.2 鉴权与身份表达（G21、BR-016）

本迭代不实现真实认证，操作人身份由请求头携带的标识字段表达，权限在应用服务层静态校验（`require_role`）：

| 头字段 | 含义 | 角色 |
| --- | --- | --- |
| `X-User-Id` | 读者标识 | `READER`（本人数据归属校验） |
| `X-Librarian-Id` | 图书管理员标识 | `LIBRARIAN` |
| `X-Admin-Id` | 系统管理员标识 | `SYSTEM_ADMIN` |

- 三者至多携带其一；应用服务据所携头字段判定 `operator_role`。
- 读者仅可访问本人数据（FR-013、FR-014 数据归属校验，BR-016）。
- 若请求同时携带多个身份头字段，返回 `400 VALIDATION_FAILED`（`code: AMBIGUOUS_IDENTITY`），应用服务层拒绝处理。

### 1.3 统一错误响应（`specs/09-design-model.md` §2.4、§2.5）

```json
{
  "code": "BUSINESS_RULE_VIOLATION",
  "message": "人类可读的错误说明",
  "details": { "field": "附加上下文，如 current/limit" }
}
```

| HTTP | 错误码（code） | 含义 |
| --- | --- | --- |
| 400 | `VALIDATION_FAILED` | 请求语法/格式校验失败（必填缺失、枚举非法等） |
| 403 | `PERMISSION_DENIED` | 角色不符或读者越权访问他人数据 |
| 404 | `NOT_FOUND` | 目标实体不存在（读者/标题/副本/借阅记录等） |
| 409 | `BUSINESS_RULE_VIOLATION` | 业务规则冲突（已持有效证、额度超限、重复预约等） |
| 409 | `CONCURRENCY_CONFLICT` | 并发冲突（同一副本被他人抢先借出） |
| 500 | `RULE_NOT_CONFIGURED` | 依赖的规则未配置（如罚款规则缺失，触发事务回滚） |

### 1.4 数据约定

- 金额：数据库以「分」存储（INTEGER，BR-017）；**API 对外一律以「元」返回两位小数**（如 `2.00`），写入时由应用服务换算为分。
- 日期时间：ISO-8601 文本（如 `2026-10-02`、`2026-10-02T14:30:00`）。
- 枚举取值（与 `specs/13-database-design.md` 一致）：

| 枚举 | 取值 |
| --- | --- |
| `reader_category` | `JUNIOR_COLLEGE` / `UNDERGRADUATE` / `POSTGRADUATE` / `DOCTORAL` / `TEACHER` |
| `item_type` | `CHINESE_BOOK` / `FOREIGN_BOOK` / `CHINESE_MAGAZINE` / `FOREIGN_MAGAZINE` / `THESIS` |
| `card_status` | `ACTIVE` / `LOST` / `FROZEN` / `CANCELLED` |
| `item_status` | `AVAILABLE` / `BORROWED` / `RESERVED` / `UNAVAILABLE` |
| `loan_status` | `ACTIVE` / `RETURNED` |
| `reservation_status` | `WAITING` / `READY` / `CANCELLED` / `FULFILLED` |
| `fine_status` | `UNPAID`（本迭代仅产生此值，Q7 裁决） |

### 1.5 模块与路由前缀（源自 `specs/09-design-model.md` §1.1）

| 模块 | 路由前缀 | 应用服务 |
| --- | --- | --- |
| reader | `/readers` | `ReaderService` |
| card | `/cards` | `CardService` |
| catalog | `/titles`、`/items` | `CatalogService` |
| circulation | `/loans` | `CirculationService` |
| reservation | `/reservations` | `ReservationService` |
| admin/policy | `/policies` | `PolicyService` |

---

## 2. 接口详述

> 每个接口包含：方法 / 路径、权限要求、请求参数、响应结果、成功场景、失败场景。

### 2.1 注册读者账号（FR-001 / UC-001）

- **方法 / 路径**：`POST /readers`
- **权限要求**：无（注册前无角色，FR-001 允许任何人）。
- **请求参数**（Body）：

  | 字段 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- |
  | `name` | string | 是 | 姓名 |
  | `reader_category` | enum | 是 | 读者分类（§1.4 枚举） |
  | `reader_no` | string | 是 | 学号/工号，业务唯一键（Q1 裁决） |
  | `contact` | string | 否 | 联系方式 |

- **响应结果**（HTTP 201）：

  ```json
  { "reader_id": 1, "reader_no": "20260001", "name": "张三",
    "reader_category": "UNDERGRADUATE", "contact": null, "registered_at": "2026-10-02" }
  ```

- **成功场景**：提交完整合法信息 → 系统校验必填项与 `reader_no` 唯一性 → 创建读者，生成唯一 `reader_id`，状态有效。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 400 | `VALIDATION_FAILED` | 必填项缺失、格式非法、`reader_category` 不在枚举内 |
  | 400 | `VALIDATION_FAILED` | `reader_no` 已被占用（`code: DUPLICATE_KEY`，唯一键冲突，BR-016、Q1 裁决） |

### 2.2 办理借阅证（FR-002 / UC-002）

- **方法 / 路径**：`POST /cards`
- **权限要求**：`SYSTEM_ADMIN`（头字段 `X-Admin-Id`）。
- **请求参数**（Header + Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-Admin-Id` | header | int | 是 | 系统管理员标识 |
  | `reader_id` | body | int | 是 | 被核发读者标识 |

- **响应结果**（HTTP 201）：

  ```json
  { "card_no": "C2026000001", "status": "ACTIVE", "issued_at": "2026-10-02T10:00:00" }
  ```

- **成功场景**：管理员指定读者 → 校验读者存在、未持有有效证（BR-001）→ 生成全局唯一 `card_no`，状态 `ACTIVE`（BR-012）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色非 `SYSTEM_ADMIN`（含 `READER`/`LIBRARIAN` 或无 `X-Admin-Id`） |
  | 404 | `NOT_FOUND` | 读者不存在或已删除 |
  | 409 | `BUSINESS_RULE_VIOLATION` | 读者已持有有效借阅证（`code: ACTIVE_CARD_EXISTS`，BR-001） |

### 2.3 查询图书（FR-010 / UC-010）

- **方法 / 路径**：`GET /titles`
- **权限要求**：`READER`（`X-User-Id`）/ `LIBRARIAN`（`X-Librarian-Id`）/ `SYSTEM_ADMIN`（`X-Admin-Id`）。
- **请求参数**（Query）：

  | 字段 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- |
  | `keyword` | string | 否 | 书名/作者模糊匹配 |
  | `isbn` | string | 否 | ISBN 精确匹配 |
  | `category_code` | string | 否 | 中图分类号 |
  | `item_type` | enum | 否 | 借出物类型 |
  | `page`、`size` | int | 否 | 分页，默认 `page=1`、`size=20` |

- **响应结果**（HTTP 200）：

  ```json
  { "total": 1, "items": [
      { "title_id": 10, "title": "软件工程", "authors": "作者A",
        "isbn": "978...", "publisher": "出版社X", "category_code": "TP31",
        "item_type": "CHINESE_BOOK", "available_count": 1 }
  ] }
  ```

  `available_count` = 该标题下 `status = AVAILABLE` 的副本数量（BR-008 判定依据）。

- **成功场景**：提交查询条件 → 检索未删除标题（BR-014）→ 统计每个标题可借副本数 → 返回列表。无匹配返回空列表（非错误）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 未携带任何合法操作人标识 |
  | 400 | `VALIDATION_FAILED` | 查询参数格式非法（如 `item_type` 不在枚举内） |

### 2.4 办理借书（FR-011 / UC-011）

- **方法 / 路径**：`POST /loans`
- **权限要求**：`LIBRARIAN`（`X-Librarian-Id`）/ `SYSTEM_ADMIN`（`X-Admin-Id`），**读者不得自行发起**（§7.1 裁决）。
- **请求参数**（Header + Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 经办人标识 |
  | `reader_id` | body | int | 是 | 被代理读者标识（必须指定，否则参数错误） |
  | `barcode` | body | string | 是 | 目标副本条码 |

- **响应结果**（HTTP 201）：

  ```json
  { "loan_id": 1001, "item_barcode": "B0001",
    "due_date": "2026-11-01", "operator_id": 5 }
  ```

  `due_date` = 借出日期 + 读者分类的借阅期限（BR-002、BR-017），`operator_id` 记录经办人。

- **成功场景**：校验操作人角色与借阅证有效（BR-012）→ 校验额度（BR-002）与无超期未还（BR-005）→ 校验副本 `AVAILABLE`（BR-006）→ 创建借阅记录、副本置 `BORROWED`（状态条件更新）→ 同事务提交（BR-015）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色为 `READER`，或未指定 `reader_id`（参数错误） |
  | 404 | `NOT_FOUND` | 读者不存在 / 副本不存在或已剔旧 |
  | 409 | `BUSINESS_RULE_VIOLATION` | 借阅证非 `ACTIVE`（`CARD_NOT_ACTIVE`）；已达额度上限（`BORROW_LIMIT_EXCEEDED`，含 `current`/`limit`）；存在超期未还（`OVERDUE_LOAN_EXISTS`）；副本非 `AVAILABLE`（`ITEM_NOT_AVAILABLE`） |
  | 409 | `CONCURRENCY_CONFLICT` | 并发借出同一副本，状态条件更新影响行数为 0（BR-015） |

### 2.5 办理还书（FR-012 / UC-012）

- **方法 / 路径**：`POST /loans/{loan_id}/return`
- **权限要求**：`LIBRARIAN` / `SYSTEM_ADMIN`（读者不得自行发起）。
- **请求参数**（Header + Path + Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 经办人标识 |
  | `loan_id` | path | int | 是 | 借阅记录标识 |
  | `reader_id` | body | int | 是 | 被代理读者标识（用于一致性校验） |

- **响应结果**（HTTP 200）：

  ```json
  { "returned_at": "2026-10-02", "overdue_days": 10,
    "fine_amount": 2.00, "fine_status": "UNPAID",
    "item_disposition": "AVAILABLE" }
  ```

  `item_disposition`：`AVAILABLE`（无预约）或 `RESERVED_TO:<reader_id>`（存在有效预约，BR-009/010）；`fine_amount` 以元返回两位小数，`fine_status` 仅 `UNPAID`（Q7）；未超期时 `overdue_days=0`、`fine_amount=0`。

- **成功场景**：校验记录存在且未归还 → 记录归还日期 → 计算逾期天数（BR-017）→ 超期则生成 `UNPAID` 罚款（BR-003/004/013）→ 副本置 `RESERVED`（有预约）或 `AVAILABLE` → 同事务提交（BR-015）。借阅证挂失/冻结/注销仍允许归还（BR-012）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色为 `READER`，或未指定 `reader_id` |
  | 404 | `NOT_FOUND` | 借阅记录不存在，或对应副本已剔除 |
  | 409 | `BUSINESS_RULE_VIOLATION` | 借阅记录已归还（重复归还，`code: LOAN_ALREADY_RETURNED`） |
  | 500 | `RULE_NOT_CONFIGURED` | 超期但罚款规则未配置该 `item_type`，随还书事务整体回滚（BR-015） |

### 2.6 查询与结算超期罚款（FR-015 / UC-015）

- **方法 / 路径**：
  - `GET /fines?reader_id={id}&status=UNPAID`
  - `POST /fines/calculate`
- **权限要求**：`LIBRARIAN`（`X-Librarian-Id`）/ `SYSTEM_ADMIN`（`X-Admin-Id`），**读者不得自行发起**（FR-015）。
- **请求参数**（Header + Query/Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 经办人标识 |
  | `reader_id` | query/body | int | 否 | 目标读者（`GET` 列表查询与 `POST` 结算二选一必填） |
  | `loan_id` | body | int | 否 | 借阅记录标识（`POST /fines/calculate` 与 `reader_id` 二选一） |
  | `status` | query | enum | 否 | 罚款状态，默认 `UNPAID`（本迭代仅产生此值，Q7 裁决） |

- **响应结果**（HTTP 200）：

  ```json
  { "items": [
      { "fine_id": 3001, "loan_id": 1001, "item_type": "CHINESE_BOOK",
        "overdue_days": 10, "daily_rate": 0.20, "amount": 2.00, "status": "UNPAID" }
  ] }
  ```

  `FineView` 字段：`fine_id`、`loan_id`、`item_type`、`overdue_days`、`daily_rate`（元）、`amount`（元，已封顶）、`status`（仅 `UNPAID`）。

- **成功场景**：校验操作人角色 → 加载 `Loan` → `FineCalculator.overdue_days` 计算逾期天数（BR-017）→ 按 `item_type` 取 `FineRule` 单价（BR-003）→ `calculate` + `capped` 应用封顶（BR-004）→ 生成或查询 `UNPAID` 的 `FineRecord`（BR-013、BR-017）；`GET` 返回指定读者未缴罚款集合。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色为 `READER` |
  | 404 | `NOT_FOUND` | 借阅记录不存在（如 `loan_id` 无效或已剔除） |
  | 500 | `RULE_NOT_CONFIGURED` | `FineRule` 未配置该 `item_type`，随结算事务整体回滚（BR-015） |

### 2.7 查询借阅信息（FR-013 / UC-013）

- **方法 / 路径**：`GET /loans` 或 `GET /readers/me/loans`
- **权限要求**：`READER`（`X-User-Id`，仅查本人）/ `LIBRARIAN` / `SYSTEM_ADMIN`（可查指定读者）。
- **请求参数**（Header + Query）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-User-Id` / `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 操作人标识 |
  | `reader_id` | query | int | 否 | 目标读者（读者本人省略，取自身 `X-User-Id`） |

- **响应结果**（HTTP 200）：

  ```json
  { "items": [
      { "loan_id": 1001, "item_barcode": "B0001", "borrowed_at": "2026-10-01",
        "due_date": "2026-11-01", "returned_at": null, "is_overdue": false,
        "fine_amount": 0.00, "fine_status": null }
  ] }
  ```

  含在借与历史记录；`is_overdue` 由当前日期与 `due_date` 计算（BR-017）；关联罚款金额与状态来自 `fine_records`。

- **成功场景**：校验权限与数据归属 → 检索该读者全部借阅记录及关联罚款 → 计算每条逾期状态 → 返回列表。无任何记录返回空列表（成功）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 读者查询他人数据（BR-016） |
  | 404 | `NOT_FOUND` | 读者不存在 |

### 2.8 预约图书（FR-014 / UC-014）

- **方法 / 路径**：`POST /reservations`
- **权限要求**：`READER`（`X-User-Id`，本人发起）/ `LIBRARIAN` / `SYSTEM_ADMIN`（可代读者发起）。
- **请求参数**（Header + Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-User-Id` / `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 操作人标识（`READER` 时 `reader_id` 取自身） |
  | `title_id` | body | int | 是 | 预约标题标识 |
  | `reader_id` | body | int | 否 | 仅管理员代发起时显式传入；读者本人省略 |

- **响应结果**（HTTP 201）：

  ```json
  { "reservation_id": 2001, "queue_position": 2, "status": "WAITING" }
  ```

  `queue_position` 为视图层动态计算字段（按 `created_at` 升序的排位），**不持久化到 `Reservation` 实体**（见 UC-014 设计）。

- **成功场景**：校验操作人权限与数据归属 → 校验借阅证 `ACTIVE`（BR-012）→ 经 `ReservationQueue.enqueue` 校验（标题下无 `AVAILABLE` 副本 BR-008、有效预约数 < 3 BR-011、无重复有效预约 Q6）→ 创建 `WAITING` 预约，进入 FIFO 队列 → 同事务提交（BR-015）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色不符，或读者越权操作他人预约（BR-016） |
  | 404 | `NOT_FOUND` | 标题不存在或已删除 |
  | 409 | `BUSINESS_RULE_VIOLATION` | 借阅证非 `ACTIVE`（`CARD_NOT_ACTIVE`）；存在 `AVAILABLE` 副本（`RESERVATION_NOT_ALLOWED: AVAILABLE_EXISTS`，BR-008）；有效预约数已达 3（`RESERVATION_NOT_ALLOWED: LIMIT_REACHED`，BR-011）；重复有效预约（`RESERVATION_NOT_ALLOWED: DUPLICATE`，Q6） |

### 2.9 添加图书标题信息（FR-006 / UC-006）

- **方法 / 路径**：`POST /titles`
- **权限要求**：`LIBRARIAN` / `SYSTEM_ADMIN`。
- **请求参数**（Header + Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 操作人标识 |
  | `title` | body | string | 是 | 书名/题名 |
  | `authors` | body | string | 否 | 作者 |
  | `isbn` | body | string | 否 | ISBN（论文类可空） |
  | `publisher` | body | string | 否 | 出版社（论文类可空） |
  | `category_code` | body | string | 否 | 中图分类号 |
  | `item_type` | body | enum | 是 | 借出物类型（§1.4 枚举，决定罚款规则取值） |

- **响应结果**（HTTP 201）：

  ```json
  { "title_id": 10, "title": "软件工程", "item_type": "CHINESE_BOOK", "status": "ACTIVE" }
  ```

- **成功场景**：语法校验 → 创建标题记录（逻辑删除标记 `deleted=0`），该标题下暂无副本。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色为 `READER` |
  | 400 | `VALIDATION_FAILED` | 必填项缺失、`item_type` 不在枚举内 |

### 2.10 添加馆藏副本（FR-008 / UC-008）

- **方法 / 路径**：`POST /titles/{title_id}/items`
- **权限要求**：`LIBRARIAN` / `SYSTEM_ADMIN`。
- **请求参数**（Header + Path + Body）：

  | 字段 | 位置 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- | --- |
  | `X-Librarian-Id` / `X-Admin-Id` | header | int | 是 | 操作人标识 |
  | `title_id` | path | int | 是 | 所属标题标识 |
  | `barcode` | body | string | 是 | 条码，全局唯一（FR-008） |
  | `location` | body | string | 是 | 馆藏位置 |
  | `item_type` | body | enum | 是 | 借出物类型（与标题一致） |
  | `language` / `edition` / `issue_no` / `advisor` / `awarding_unit` / `degree` | body | string | 否 | 子类专属属性（按 `item_type` 取值，论文可空，C10） |

- **响应结果**（HTTP 201）：

  ```json
  { "item_id": 5001, "barcode": "B0001", "status": "AVAILABLE", "title_id": 10 }
  ```

- **成功场景**：校验标题存在且未删除 → 校验 `barcode` 全局唯一（`uq_items_barcode`）→ 经 `LibraryItemFactory` 创建正确子类，初始 `AVAILABLE` → 同事务保存。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色为 `READER` |
  | 404 | `NOT_FOUND` | 标题不存在或已删除 |
  | 400 | `VALIDATION_FAILED` | `barcode` 重复、`language` 与 `item_type` 不一致、必填缺失 |

### 2.11 维护借阅规则和罚款规则（FR-016 / UC-016）

- **方法 / 路径**：`PUT /policies/borrow-rules` 与 `PUT /policies/fine-rules`
- **权限要求**：`SYSTEM_ADMIN`（头字段 `X-Admin-Id`）。

#### 2.11.1 借阅规则

- **方法 / 路径**：`PUT /policies/borrow-rules`
- **请求参数**（Body）：

  | 字段 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- |
  | `category` | enum | 是 | 读者分类（§1.4 枚举，BR-002） |
  | `max_books` | int | 是 | 借阅册数上限（非负） |
  | `loan_days` | int | 是 | 借阅期限（天，非负） |

- **响应结果**（HTTP 200）：

  ```json
  { "category": "UNDERGRADUATE", "max_books": 5, "loan_days": 30, "updated_at": "2026-10-02T12:00:00" }
  ```

#### 2.11.2 罚款规则

- **方法 / 路径**：`PUT /policies/fine-rules`
- **请求参数**（Body）：

  | 字段 | 类型 | 必填 | 说明 |
  | --- | --- | --- | --- |
  | `item_type` | enum | 是 | 借出物类型（BR-003） |
  | `daily_rate` | number(元) | 是 | 超期日罚金（元，非负；接口层换算为分存储） |
  | `cap` | number(元) | 否 | 单笔封顶（元，默认 50.00，BR-004） |

- **响应结果**（HTTP 200）：

  ```json
  { "item_type": "CHINESE_BOOK", "daily_rate": 0.20, "cap": 50.00, "updated_at": "2026-10-02T12:00:00" }
  ```

- **成功场景**：校验操作人角色 → 校验参数合法（非负、非空、枚举已知）→ 保存/更新规则；后续借阅与罚款结算按新规则（Q11：仅对未来生效，历史不变）。
- **失败场景**：

  | HTTP | code | 触发条件 |
  | --- | --- | --- |
  | 403 | `PERMISSION_DENIED` | 角色非 `SYSTEM_ADMIN`（含 `READER`/`LIBRARIAN`） |
  | 400 | `VALIDATION_FAILED` | 参数为负数、空值、未知 `category`/`item_type` |

---

## 3. 附录：应用服务方法签名映射

> 便于实现与测试对照（`specs/09-design-model.md` §3）。返回值经 DTO 映射后对外暴露，领域实体不直接作为出入参（NFR-001）。

| 接口 | Application Service 方法签名 | 关联用例 |
| --- | --- | --- |
| 注册读者 | `ReaderService.register(reader_no, name, reader_category, contact) -> Reader` | UC-001 |
| 办理借阅证 | `CardService.issue_card(operator_id, operator_role, reader_id) -> BorrowCard` | UC-002 |
| 查询图书 | `CatalogService.search_titles(keyword?, isbn?, category_code?, item_type?, page, size) -> list[BookTitle]` | UC-010 |
| 办理借书 | `CirculationService.borrow_book(operator_id, operator_role, reader_id, barcode) -> Loan` | UC-011 |
| 办理还书 | `CirculationService.return_book(operator_id, operator_role, reader_id, loan_id) -> Loan` | UC-012 |
| 查询借阅信息 | `CirculationService.list_loans(operator_id, operator_role, reader_id) -> list[Loan]` | UC-013 |
| 预约图书 | `ReservationService.create_reservation(operator_id, operator_role, reader_id, title_id) -> Reservation` | UC-014 |
| 添加图书标题 | `CatalogService.create_title(operator_id, operator_role, payload) -> BookTitle` | UC-006 |
| 添加馆藏副本 | `CatalogService.add_item(operator_id, operator_role, title_id, payload) -> LibraryItem` | UC-008 |
| 维护借阅规则 | `PolicyService.save_borrow_policy(operator_id, operator_role, category, max_books, loan_days) -> BorrowPolicy` | UC-016 |
| 维护罚款规则 | `PolicyService.save_fine_rule(operator_id, operator_role, item_type, daily_rate_cents, cap_cents) -> FineRule` | UC-016 |
| 查询/结算罚款 | `FineService.calculate(operator_id, operator_role, reader_id | loan_id) -> FineRecord` | UC-015 |
| 罚款列表查询 | `FineService.list_unpaid(operator_id, operator_role, reader_id) -> list[FineRecord]` | UC-015 |

> 所有应用服务方法均携带 `operator_id` 与 `operator_role` 作为权限校验依据（BR-016、G21）；一个方法对应一个用例动作，事务边界在应用服务层开启与提交（架构 §6）。

---

## 4. 追溯矩阵（接口 → 需求 → 业务规则）

| 接口 | 需求 | 业务规则 |
| --- | --- | --- |
| 注册读者 | FR-001 | BR-002、BR-016 |
| 办理借阅证 | FR-002 | BR-001、BR-012、BR-016 |
| 查询图书 | FR-010 | BR-006、BR-007、BR-014、BR-016 |
| 办理借书 | FR-011 | BR-002、BR-005、BR-006、BR-012、BR-015、BR-016、BR-017 |
| 办理还书 | FR-012 | BR-002、BR-003、BR-004、BR-006、BR-009、BR-010、BR-012、BR-013、BR-015、BR-016、BR-017 |
| 查询借阅信息 | FR-013 | BR-013、BR-014、BR-016 |
| 预约图书 | FR-014 | BR-006、BR-008、BR-009、BR-010、BR-011、BR-012、BR-016 |
| 添加图书标题 | FR-006 | BR-003、BR-007、BR-016 |
| 添加馆藏副本 | FR-008 | BR-006、BR-007、BR-016 |
| 维护规则 | FR-016 | BR-002、BR-003、BR-004、BR-016 |
| 查询/结算罚款 | FR-015 | BR-003、BR-004、BR-013、BR-017 |
