# D1 交付物 · 前端业务所需的接口缺口清单（给 B）

| 项 | 内容 |
| --- | --- |
| 编制 | 组员 D（前端业务负责人） |
| 日期 | 2026-11-29（D1） |
| 接收方 | **B**（后端 API 负责人）；抄送 **C**（前端基础，需同步 api 模块与类型） |
| 配套文件 | `D-D1-页面原型与字段清单.md`（页面字段来源；本文件 G-xx 编号与其中的引用一一对应） |
| 盘点基线 | `src/api/routers/*.py`、`src/api/schemas/*.py`（当前工作区实际代码）、`specs/14-api-spec.md` v1、`db/mysql/01_schema.sql` v1 |
| 盘点时间 | 2026-11-29 16:00 前后（工作区 `master` 分支，含未提交修改） |

> 用法：本文件是 D 的**一次性需求提单**，不是契约本身。B 冻结 OpenAPI 时逐条回应（采纳 / 改路径 / 降级 / 不做），D 按回应调整页面，不再逐页反复打扰。

---

## 1. 现状盘点（已存在的 15 个接口）

| # | 方法 | 路径 | 当前返回/限制 | 前端可用于 |
| --- | --- | --- | --- | --- |
| 1 | POST | `/api/v1/readers` | `ReaderView`，无 `grade`/`department` | 新增读者（半可用） |
| 2 | POST | `/api/v1/cards` | `CardView`，仅 `card_no/status/issued_at` | 办证 |
| 3 | POST | `/api/v1/titles` | `TitleView` | 新增标题 |
| 4 | POST | `/api/v1/titles/{title_id}/items` | `ItemView` | 新增副本 |
| 5 | GET | `/api/v1/titles` | `{total, items}`，含 `available_count` | 馆藏检索（缺 `item_count`） |
| 6 | POST | `/api/v1/loans` | `LoanView`；入参 `reader_id` + `barcode` | 借书（需先换 id） |
| 7 | POST | `/api/v1/loans/{loan_id}/return` | `ReturnView` | 还书 |
| 8 | GET | `/api/v1/loans/readers/me/loans` | `{items}` 无 `total` | 我的借阅 |
| 9 | GET | `/api/v1/loans?reader_id=` | `{items}` 无 `total`；馆员必填 `reader_id` | 按读者查借阅 |
| 10 | GET | `/api/v1/fines?reader_id=&status=` | `{items}`；馆员必填 `reader_id` | 按读者查未缴罚款 |
| 11 | POST | `/api/v1/fines/calculate` | 单笔结算 | 结算罚款 |
| 12 | PUT | `/api/v1/policies/borrow-rules` | 单条 upsert | 保存借阅规则 |
| 13 | PUT | `/api/v1/policies/fine-rules` | 单条 upsert | 保存罚款规则 |
| 14 | POST | `/api/v1/admins` | `LibrarianView`，无 `password`/`role` 入参 | 新增管理员（不可登录） |
| 15 | POST | `/api/v1/reservations` | `ReservationView`（含 `queue_position`） | 预约 |

**结论**：15 个接口覆盖了"写"的主干（借、还、办证、编目、规则），但**读**（列表/详情/分页/筛选）几乎全缺，且没有认证与统计。这决定了 D 的 13 个页面里，**只有 `/circulation` 的借出/归还、`/catalog` 的检索可直连**，其余页面在没有 mock 的情况下无法联调。

---

## 2. 三条契约级变更（P0，冻结前必须定）

| 编号 | 变更 | 现状 | 建议 | 影响面 |
| --- | --- | --- | --- | --- |
| **G-01** | 列表统一封装 | `GET /titles` 是 `{total,items}`；`/loans`、`/fines`、`/cards`… 是 `{items}` | **所有列表接口统一 `{items,total,page,size}`**，入参统一 `page`/`size`（默认 1/20）、`keyword`/`status` 等筛选名 | 13 个页面的 `ProTable`、C 的 `fetch` 签名；一旦不统一，D 要为每个列表写适配器 |
| **G-02** | 认证替换身份头 | 现为 `X-User-Id`/`X-Librarian-Id`/`X-Admin-Id` | `POST /auth/login` → `{token, role, id, name}`；`GET /auth/me`；后续请求改 `Authorization: Bearer`；旧头仅测试环境保留 | C 的拦截器与路由守卫、D 的页面首屏（取 `me` 决定菜单）；**这是 C/D 能否并行开工的分叉点** |
| **G-03** | 工作台按"证号"入参 | 借书需 `reader_id`；工作台输入的是**借阅证号** | 新增 `GET /readers/by-card/{card_no}` 一次性返回读者+证+额度+逾期+预约+欠费聚合；`POST /loans` 建议同时接受 `card_no`（二选一，避免前端多打一轮） | `/circulation` 关键路径的步数（能否做到 ≤3 步） |

> G-01 若 B 选择"不改，前端适配"：D 接受，但需 C 在 `ProTable` 里兼容两种返回形状，且 `total` 缺失时只能显示"已加载 N 条"，分页器退化为"上一页/下一页"。**建议还是统一。**

---

## 3. 接口缺口清单（按模块）

> 优先级：**P0** = 阻塞关键路径或全部页面开工；**P1** = 阻塞单个页面开工；**P2** = 功能补齐；**P3** = 演示可选。
> "需就绪"= 对应页面开工前一天（按交接总表"B→D 按页面开工前一天"）。

### 3.1 认证（T11）

| 编号 | 接口 | 请求 | 响应 | 优先级 | 需就绪 | 用于页面 |
| --- | --- | --- | --- | --- | --- | --- |
| G-02a | `POST /auth/login` | `{account, password}`（证号/工号/账号） | `{token, role, id, name}` | P0 | D2 | 登录页（C）+ 全部 |
| G-02b | `GET /auth/me` | — | `{id, role, name, account, extra{reader_no/card_no…}}` | P0 | D2 | 布局、个人中心 |
| G-02c | `POST /auth/logout` | — | 204 | P3 | — | 退出（可选，前端可只清 token） |

> `role` 取值 `READER`/`LIBRARIAN`/`SYSTEM_ADMIN`；读者登录后 `me` 需带 `reader_id`，否则 `/me` 页无法定位本人。

### 3.2 读者（T13）

| 编号 | 接口 | 关键字段 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-04a | `GET /readers` | 筛选 `keyword/reader_category/card_status/has_overdue/include_deleted`；返回含 `card_no/card_status/active_count/max_books` | P1 | D1 | `/readers` |
| G-04b | `GET /readers/{id}` | 读者全字段 + 证 + 在借数 + 欠费 | P1 | D1 | 详情抽屉 |
| G-04c | `PUT /readers/{id}` | `name/contact/grade/department`（`reader_no` 不可改） | P1 | D1 | 编辑 |
| G-04d | `DELETE /readers/{id}` | 逻辑删除；有在借/欠费 → 409 | P1 | D1 | 删除 |
| G-04e | `GET /readers/by-card/{card_no}` | 见 G-03 | **P0** | D3 | 工作台 |
| G-04f | `POST /readers` 补充 | 现缺 `grade/department`，建议入参补齐 | P2 | D1 | 新增读者 |

### 3.3 借阅证（T14）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-05a | `GET /cards` | 筛选 `keyword/status/reader_no`；返回 `card_no/reader_no/name/status/issued_at/updated_at` | P1 | D1 | `/cards` |
| G-05b | `PATCH /cards/{id}` | `{status}`；仅允许 ACTIVE↔LOST/FROZEN，CANCELLED 单向 | P1 | D1 | 挂失/冻结/恢复 |
| G-05c | `POST /cards/{id}/reissue` | 补办：旧证→`CANCELLED`，生成新证 | P2 | D2 | 补办 |
| G-05d | `DELETE /cards/{id}` | 注销：**须落 `status=CANCELLED`**，不能只 `deleted=1`（否则重办撞 `uq_cards_active_reader`） | P1 | D1 | 注销 |

> ⚠️ 依赖 A 确认"注销"的落库口径（见页面清单 Q3）。

### 3.4 编目与副本（T15）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-06a | `GET /titles/{id}` | 标题详情 + `item_count`/`available_count` | P1 | D2 | `/titles`、`/catalog` 抽屉 |
| G-06b | `PUT /titles/{id}` | `title/authors/isbn/publisher/category_code`；`item_type` 不可改 | P1 | D2 | 编辑 |
| G-06c | `DELETE /titles/{id}` | 有副本 → 409 | P1 | D2 | 删除 |
| G-06d | `GET /titles/{id}/items` | 副本列表（含 `deleted` 过滤） | P1 | D2 | 副本抽屉 |
| G-06e | `DELETE /items/{id}` | 剔旧（逻辑删除）；在借/预约 → 409 | P1 | D2 | 剔旧 |
| G-06f | `GET /items/by-barcode/{barcode}` | 副本 + 书名 + 状态 + 位置 | **P0** | D3 | 工作台 |
| G-06g | `GET /titles` 补充 | 加 `item_count`（现只有 `available_count`） | P2 | D2 | `/titles` |

### 3.5 借阅与工作台（T16）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-07a | `GET /loans`（全量） | 馆员/管理员不传 `reader_id` 也可查；筛选 `keyword/status/overdue_only/borrowed_from/borrowed_to`；分页 | **P0** | D3 | `/loans`、工作台还书列表 |
| G-07b | `GET /loans` 返回字段补充 | 现 `LoanSummaryView` 缺 `title/reader_no/reader_name/status`；补上后 `/loans` 才能一屏展示 | **P0** | D3 | `/loans` |
| G-07c | `GET /loans/{id}` | 单条详情（含图书、读者、罚款） | P2 | D4 | 详情抽屉 |
| G-07d | `POST /loans` 补充 | 可选接受 `card_no`（与 `reader_id` 二选一） | P1 | D3 | 工作台省一次请求 |

### 3.6 预约（T17）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-08a | `GET /reservations` | 筛选 `keyword/status/reader_id/title_id`；返回含 `title/authors/reader_no/reader_name/queue_position/ready_at/expire_at` | P1 | D4 | `/reservations`、`/me` Tab2 |
| G-08b | `POST /reservations/{id}/cancel` | `WAITING`/`READY` → `CANCELLED`；取消后可再约 | P1 | D4 | 取消 |
| G-08c | `POST /reservations/release-expired` | 管理端"立即释放过期预约"按钮（A 的事件降级用） | P2 | D6 | `/system` 或 `/reservations` |

### 3.7 罚款（T18）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-09a | `GET /fines`（全量） | 馆员不传 `reader_id` 也可查；筛选 `status/keyword/date_from/date_to`；返回补 `reader_no/reader_name/title/created_at/paid_at` | P1 | D4 | `/fines` |
| G-09b | `POST /fines/{id}/pay` | `UNPAID`→`PAID` + `paid_at`；已缴 → 409 | P1 | D4 | 缴纳 |
| G-09c | `GET /fines/summary` | `{unpaid_count, unpaid_amount, paid_this_month}` | P2 | D5 | `/fines` 汇总条、仪表盘 |

### 3.8 规则（T19）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-10a | `GET /policies/borrow-rules` | 5 条全量（含 `updated_at`） | P2 | D5 | `/policies` |
| G-10b | `GET /policies/fine-rules` | 5 条全量（`daily_rate` 元、`cap` 元） | P2 | D5 | `/policies` |

### 3.9 管理员（T19）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-11a | `GET /admins` | 列表（`staff_no/name/role/created_at`），分页 | P2 | D5 | `/admins` |
| G-11b | `DELETE /admins/{id}` | 逻辑删除；不能删自己 | P2 | D5 | 删除 |
| G-11c | `POST /admins` 补充 | 入参加 `password`（必填）与 `role`；否则新建的账号无法登录 | **P1** | D2 | 新增管理员 |
| G-11d | `PATCH /admins/{id}/password` | 重置密码 | P3 | — | 可选 |

### 3.10 统计（T20）

| 编号 | 接口 | 响应 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-12a | `GET /stats/overview` | `{active_loans, today_borrowed, today_returned, overdue_loans, unpaid_fines, unpaid_amount, waiting_reservations, generated_at}` | P1 | D5 | `/dashboard` |
| G-12b | `GET /stats/trend?days=30` | `[{date, borrowed, returned}]` | P1 | D5 | 趋势图 |
| G-12c | `GET /stats/top-books?limit=10` | `[{title_id, title, authors, borrow_count}]` | P1 | D5 | TOP10 |
| G-12d | `GET /stats/overdue?limit=10` | `[{loan_id, reader_no, reader_name, title, due_date, overdue_days}]` | P2 | D5 | 逾期清单 |
| G-12e | 上述接口的**角色裁剪** | 读者 Token 只能拿到本人维度（或返回 403） | **P0** | D5 | 安全要求 |

> ⚠️Q1：若 B 决定读者也拿全馆数据，D 会在前端隐藏区块，但**数据已下发即属泄露**，建议在接口层裁剪。

### 3.11 导入导出（T21）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-13a | `GET /admin/import/template?target=readers\|items` | 下载 CSV 模板 | P2 | D6 | `/system` |
| G-13b | `POST /admin/import/readers` | multipart 上传；返回 `{batch_id,total,success,failed,errors[]}` | P2 | D6 | `/system` |
| G-13c | `POST /admin/import/items` | 同上 | P2 | D6 | `/system` |
| G-13d | `GET /admin/import/logs` | 批次列表（`import_logs` 表） | P2 | D6 | `/system` |
| G-13e | `GET /admin/export/{loans\|fines\|readers}` | CSV 导出 | P3 | D7 | 可选 |

### 3.12 系统工具（T38）

| 编号 | 接口 | 说明 | 优先级 | 需就绪 | 页面 |
| --- | --- | --- | --- | --- | --- |
| G-14a | `GET /system/demo-queries` | 返回演示 SQL 清单（只读文本，A 的 T28） | P3 | D7 | `/system` |
| G-14b | `POST /system/demo-procedures/{name}` | 白名单存储过程调用（A 的 T25） | P3 | D7 | `/system` |

> ⚠️Q9：不建议开放任意 SQL 执行接口（注入 + 误删风险）；若必须，只允许白名单 + 只读账号。

---

## 4. 汇总与排期建议

| 优先级 | 数量 | 内容 | 建议就绪 |
| --- | --- | --- | --- |
| P0 | 8 | G-01（分页）、G-02a/b（认证）、G-03 + G-04e（按证号查读者）、G-06f（按条码查副本）、G-07a/b（全量借阅+字段）、G-12e（统计裁剪） | **D2 下班前**（其中 G-01/G-02 属 D1 契约冻结） |
| P1 | 17 | 读者 CRUD、借阅证、编目详情/编辑/删除、副本列表/删除、预约列表/取消、罚款全量/缴纳、统计 4 接口、管理员新增补 password | D3–D5，按页面开工前一天 |
| P2 | 11 | 规则查询、管理员列表/删除、导入 4 接口、罚款汇总、预约释放、读者字段补齐 | D5–D6 |
| P3 | 4 | 登出、重置密码、导出、SQL 演示 | D7 或不做 |

**关键路径提醒**：`/circulation`（T35，D4 开工）只依赖 3 个接口 —— **G-04e（按证号查读者）、G-06f（按条码查副本）、G-07a/b（在借列表）**。这三个是 D 的 P0，也是 E 的 E2E（T41）的前置。若 D3 下班前拿不到，D 会按团队文档规则升级组长。

---

## 5. 请 B 确认的清单（勾选后回我，我据此调整页面）

- [ ] G-01 列表统一 `{items,total,page,size}`：采纳 / 不改（前端适配）
- [ ] G-02 认证：`POST /auth/login` + `GET /auth/me` 的字段与本清单一致？`me` 是否含 `reader_id`？
- [ ] G-03 工作台：是否提供 `GET /readers/by-card/{card_no}` 聚合接口？是否接受 `POST /loans` 传 `card_no`？
- [ ] G-04f `POST /readers` 是否补 `grade`/`department`？
- [ ] G-05d 借阅证"注销"落 `status=CANCELLED`（需 A 同确认）
- [ ] G-07b `GET /loans` 是否补 `title`/`reader_no`/`reader_name`/`status`
- [ ] G-12e 统计接口是否按角色裁剪（读者不出全馆数据）
- [ ] G-13 导入是否本期做（T38 可延后到 D8）
- [ ] 错误码：是否沿用 `{code,message,details}`，`details.reason` 是否补齐本清单 §1.5 的 9 个业务码

---

## 6. 变更记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-11-29 | 首版（D1）：盘点 15 个已存在接口，提 40 个缺口（P0 8 / P1 17 / P2 11 / P3 4），含 3 条契约级变更与 9 项确认清单 |
