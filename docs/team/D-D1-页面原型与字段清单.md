# D1 交付物 · 前端业务页面原型与字段清单

| 项 | 内容 |
| --- | --- |
| 编制 | 组员 D（前端业务负责人） |
| 日期 | 2026-11-29（D1） |
| 对应任务 | T32–T38（本文件为全部页面的开工前输入，非页面代码） |
| 下游接收方 | **B**（确认接口缺口，见配套文件 `D-D1-接口缺口清单-给B.md`）、**C**（通用组件 `ProTable`/`StatusTag`/`FormDrawer`/`ChartCard` 的 props 需求，C 的 T31 以此为输入） |
| 事实来源 | `db/mysql/01_schema.sql`（A，唯一事实来源）、`specs/14-api-spec.md` v1、`src/api/schemas/*.py`（现有 DTO）、团队任务文档第五部分 |
| 状态 | 待 B 确认接口、待 C 确认组件 props；标 **⚠️Q** 的为待裁决项 |

> 本文件只定"页面长什么样、字段从哪来、交互怎么走"，不写实现。字段名一律用后端 DTO 字段名（snake_case），前端展示名用中文，二者映射见各页字段表。

---

## 1. 全局约定

### 1.1 页面与角色矩阵（13 个路由）

| # | 路由 | 页面 | 读者 | 馆员 | 管理员 | 任务 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `/dashboard` | 仪表盘 | ✅（个人视图）⚠️Q1 | ✅ | ✅ | T32 |
| 2 | `/readers` | 读者管理 | ❌ | ✅ | ✅ | T33 |
| 3 | `/cards` | 借阅证管理 | ❌ | ❌ | ✅ | T33 |
| 4 | `/titles` | 图书编目 | ❌ | ✅ | ✅ | T34 |
| 5 | `/catalog` | 馆藏检索 | ✅ | ✅ | ✅ | T34 |
| 6 | `/circulation` | 借还工作台 | ❌ | ✅ | ✅ | T35 |
| 7 | `/loans` | 借阅记录 | ✅（仅本人） | ✅ | ✅ | T36 |
| 8 | `/reservations` | 预约管理 | ✅（仅本人） | ✅ | ✅ | T36 |
| 9 | `/fines` | 罚款管理 | ❌（本人罚款走 `/me`） | ✅ | ✅ | T36 |
| 10 | `/policies` | 规则配置 | ❌ | ❌（只读？⚠️Q5） | ✅ | T37 |
| 11 | `/admins` | 管理员管理 | ❌ | ❌ | ✅ | T37 |
| 12 | `/me` | 个人中心 | ✅ | ❌ | ❌ | T37 |
| 13 | `/system` | 系统工具 | ❌ | ❌ | ✅ | T38 |

> 团队文档正文写"14 个页面"，但页面清单表只列 13 条路由。差的 1 个推测为 C 的登录页 `/login` 或 403 页，**不计入 D 的 T32–T38**。⚠️Q4 待组长确认。

### 1.2 交互硬规范（13 页统一，验收逐条查）

| 规范 | 要求 |
| --- | --- |
| 三态 | 每个列表/详情必须有 **加载态**（骨架或 `v-loading`）、**空态**（`el-empty` + 一句引导语）、**错误态**（错误码文案 + "重试"按钮）；403 单独显示"无权限"而非通用错误 |
| 二次确认 | 删除、注销、缴纳、释放预约、批量操作一律 `ConfirmButton`；确认文案含对象标识（如"确认注销借阅证 C2026000001？"） |
| 提交防重 | 提交按钮点击后立即 `loading` + 禁用，请求结束才恢复；成功后关闭抽屉并刷新列表 |
| 金额 | 后端返回"元"浮点，前端统一 `formatMoney(v) = v.toFixed(2)`；只读展示，不在前端做分↔元换算 |
| 日期 | `YYYY-MM-DD`；日期时间 `YYYY-MM-DD HH:mm`；空值显示 `—` |
| 状态 | 一律走 C 的 `StatusTag`，**禁止页面内写中文判断**；映射表见 §1.4 |
| 列表分页 | 默认 `page=1&size=20`，`size` 可选 20/50/100；分页器显示"共 N 条" |
| 关键词搜索 | 输入框回车或点"查询"触发；重置按钮清空全部条件并回到第 1 页 |
| 文案 | 面向业务人员，不出现英文枚举、不出现技术错误码原文（用 §1.5 映射后的中文） |

### 1.3 统一分页与错误响应封装（拟与 B 对齐，⚠️Q2）

```jsonc
// 列表响应（B 的 T10 契约）
{ "items": [ /* ... */ ], "total": 123, "page": 1, "size": 20 }

// 错误响应（沿用现网 error_handlers）
{ "code": "BUSINESS_RULE_VIOLATION", "message": "…", "details": { "reason": "CARD_NOT_ACTIVE" } }
```

> 现状不一致：`GET /titles` 已是 `{total, items}`，但 `GET /loans`、`GET /fines` 只有 `{items}`，无 `total`/`page`/`size`。见缺口清单 G-01。

### 1.4 状态枚举 → 中文/颜色（给 C 的 `StatusTag`，D 只引用）

| 枚举 | 取值 | 中文 | 色 | 依据 |
| --- | --- | --- | --- | --- |
| `card_status` | ACTIVE | 正常 | 绿 `success` | BR-012 |
| | LOST | 挂失 | 橙 `warning` | BR-012 |
| | FROZEN | 冻结 | 橙 `warning` | BR-012 |
| | CANCELLED | 已注销 | 灰 `info` | BR-012 |
| `item_status` | AVAILABLE | 可借 | 绿 `success` | BR-006 |
| | BORROWED | 在借 | 蓝 `primary` | BR-006 |
| | RESERVED | 预约保留 | 蓝 `primary` | BR-009/010 |
| | UNAVAILABLE | 停用 | 灰 `info` | BR-006 |
| `loan_status` | ACTIVE | 在借 | 蓝 `primary` | — |
| | RETURNED | 已归还 | 灰 `info` | — |
| 逾期（派生） | is_overdue=true | 逾期 | 红 `danger` | BR-017，由后端 `is_overdue` 给出 |
| `reservation_status` | WAITING | 排队中 | 蓝 `primary` | BR-009 |
| | READY | 已到书 | 橙 `warning` | BR-010 |
| | CANCELLED | 已取消 | 灰 `info` | — |
| | FULFILLED | 已借出 | 绿 `success` | — |
| `fine_status` | UNPAID | 未缴 | 红 `danger` | — |
| | PAID | 已缴 | 绿 `success` | T18 |
| `reader_category` | JUNIOR_COLLEGE | 大专生 | 无标签 | BR-002 |
| | UNDERGRADUATE | 本科生 | 无标签 | |
| | POSTGRADUATE | 硕士生 | 无标签 | |
| | DOCTORAL | 博士生 | 无标签 | |
| | TEACHER | 教师 | 无标签 | |
| `item_type` | CHINESE_BOOK | 中文图书 | 无标签 | BR-003 |
| | FOREIGN_BOOK | 外文图书 | | |
| | CHINESE_MAGAZINE | 中文期刊 | | |
| | FOREIGN_MAGAZINE | 外文期刊 | | |
| | THESIS | 学位论文 | | |

> 色板遵循团队文档"可借/正常=绿，在借/预约中=蓝，逾期/欠费=红，注销/冻结=灰"；`LOST`/`READY` 用橙是对该色板的补充（避免与"正常"混同），需 C 在 `StatusTag` 中确认。

### 1.5 错误码 → 前端提示文案

| code / details.reason | 提示（`ElMessage.error` 或表单下方） |
| --- | --- |
| `VALIDATION_FAILED` | 显示后端 `message`；若有 `details.field` 则定位到该表单项 |
| `DUPLICATE_KEY` | "编号/条码已存在，请更换" |
| `PERMISSION_DENIED` | "没有操作权限"；连续 2 次则跳 `/403` |
| `NOT_FOUND` | "数据不存在或已被删除，已刷新列表" |
| `CARD_NOT_ACTIVE` | "该读者借阅证非正常状态（挂失/冻结/注销），不能办理" |
| `BORROW_LIMIT_EXCEEDED` | "已达借阅上限（当前 {current} / 上限 {limit} 本）" |
| `OVERDUE_LOAN_EXISTS` | "该读者存在超期未还图书，请先归还" |
| `ITEM_NOT_AVAILABLE` | "该副本当前不可借（状态：{status}）" |
| `ACTIVE_CARD_EXISTS` | "该读者已有有效借阅证" |
| `LOAN_ALREADY_RETURNED` | "该借阅记录已归还，请刷新" |
| `RESERVATION_NOT_ALLOWED` | 按 `details` 细分：已有可借副本 / 预约已达 3 个 / 已预约过该图书 |
| `CONCURRENCY_CONFLICT` | "该副本刚被他人借出，请刷新后重试" |
| `RULE_NOT_CONFIGURED` | "罚款规则未配置，请联系系统管理员" |
| `FK_CONSTRAINT` | "存在关联数据，无法删除" |
| `RETRY_LATER` | "系统繁忙，请稍后重试" |
| 401 | 清 token → 跳 `/login`（C 的拦截器） |

---

## 2. `/dashboard` 仪表盘（T32 · 全部角色）

### 2.1 结构

1. **页头**：标题"仪表盘" + 右侧"数据截至 HH:mm"（取 overview 的 `generated_at`）+ 刷新按钮
2. **统计卡行**（4 张，`el-row` 4 列）：在借总数、今日借出、今日归还、逾期未还；管理员/馆员再加 2 张：未缴罚款笔数、预约排队数
3. **图表区**（2 列）：`趋势折线`（近 30 天借出/归还双线）+ `分类饼图`（馆藏按 `item_type`）
4. **榜单**：`TOP10 借阅图书` 横向条形（`ChartCard`）
5. **逾期清单**（管理员/馆员）：表格前 10 条，列：读者、书名、应还日期、逾期天数，点击行跳 `/loans?reader_no=`

### 2.2 字段来源

| 卡片/图表 | 字段 | 说明 |
| --- | --- | --- |
| 在借总数 | `active_loans` | `loans.status='ACTIVE'` 计数 |
| 今日借出 | `today_borrowed` | `borrowed_at = today` |
| 今日归还 | `today_returned` | `returned_at = today` |
| 逾期未还 | `overdue_loans` | `status='ACTIVE' AND due_date < today` |
| 未缴罚款 | `unpaid_fines` / `unpaid_amount` | `fine_records.status='UNPAID'` |
| 预约排队 | `waiting_reservations` | `reservations.status='WAITING'` |
| 趋势 | `date, borrowed, returned` | 近 30 天按日聚合 |
| 分类饼 | `item_type, count` | 副本数按 `item_type` |
| TOP10 | `title_id, title, authors, borrow_count` | 按借阅次数降序取 10 |

### 2.3 角色差异（⚠️Q1，需 B 确认）

- 馆员/管理员：全馆数据。
- 读者：第 2 行只显示"我的在借/我的逾期/我的预约/我的未缴罚款"，图表区显示"我最常借的分类"，**不显示全馆榜单与逾期清单**（涉及他人数据）。
- 若 B 的 `/stats/*` 不按角色裁剪，则由前端按 `role` 隐藏区块，但**数据本身不能下发**（安全要求，需 B 在接口层保证）。

### 2.4 状态

- 加载：卡片显示 `el-skeleton`；图表显示占位块。
- 空：无数据时图表显示"暂无数据"占位（ECharts `graphic` 文本），不白屏。
- 错误：整页 `el-result` + 重试；单块失败只降级该块（其余块保留）。
- 权限：读者访问时若接口 403，则降级为个人视图。

### 2.5 依赖接口

`GET /stats/overview`、`GET /stats/trend?days=30`、`GET /stats/top-books?limit=10`、`GET /stats/overdue?limit=10`（均**不存在，需 B 新建 T20**）。

---

## 3. `/readers` 读者管理（T33 · 馆员/管理员）

### 3.1 列表

| 列 | 字段 | 宽度 | 格式/来源 |
| --- | --- | --- | --- |
| 读者号 | `reader_no` | 130 | 文本，可复制 |
| 姓名 | `name` | 100 | 文本 |
| 读者分类 | `reader_category` | 100 | `tag`，§1.4 中文 |
| 年级/院系 | `grade` / `department` | 140 | 学生显示 `grade`，教师显示 `department`，空显示 `—` |
| 联系方式 | `contact` | 160 | 文本 |
| 注册日期 | `registered_at` | 110 | `YYYY-MM-DD` |
| 借阅证 | `card_no` + `card_status` | 160 | 有证显示证号+`StatusTag`；无证显示"未办证"灰字 |
| 在借/额度 | `active_count` / `max_books` | 100 | `3 / 5`；有逾期时数字标红并加 ⚠ 图标 |
| 操作 | — | 200 | 详情 / 编辑 / 办证 / 删除 |

### 3.2 筛选

| 控件 | 参数 | 说明 |
| --- | --- | --- |
| 关键词 | `keyword` | 匹配 `reader_no` / `name` / `contact` |
| 读者分类 | `reader_category` | 5 项下拉（含"全部"） |
| 证件状态 | `card_status` | 全部/未办证/正常/挂失/冻结/已注销 |
| 是否有逾期 | `has_overdue` | 全部/是/否 |
| 含已删除 | `include_deleted` | 默认 false（管理员可见，馆员隐藏） |

### 3.3 新增/编辑表单（`FormDrawer`）

| 字段 | 控件 | 必填 | 校验 |
| --- | --- | --- | --- |
| `reader_no` | input | ✅ | 4–32 位字母数字；编辑时只读；重复 → `DUPLICATE_KEY` 提示 |
| `name` | input | ✅ | 1–64 字 |
| `reader_category` | select | ✅ | 5 项；**切换时联动显隐** `grade`/`department` |
| `contact` | input | ❌ | ≤64 字，宽松校验（手机/邮箱/办公室均可） |
| `grade` | input / select | 学生必填⚠️Q6 | 仅 `JUNIOR_COLLEGE…DOCTORAL` 显示 |
| `department` | input | 教师必填⚠️Q6 | 仅 `TEACHER` 显示 |
| `registered_at` | date-picker | 新增时默认今天、可改 | 不得晚于今天 |

> 与 DDL 对齐：`grade`/`department` 在库里可空（`ck_readers_grade_department` 只约束"非教师不得有 department"）。**前端建议**按分类强校验（学生必填 grade、教师必填 department），需 A/B 确认是否后端也校验（⚠️Q6）。

### 3.4 行操作

| 操作 | 接口（需新建） | 交互 |
| --- | --- | --- |
| 详情 | `GET /readers/{id}` | 抽屉：基本信息 + 当前证 + 在借列表（调 `/loans?reader_id=`）+ 未缴罚款 |
| 编辑 | `PUT /readers/{id}` | 复用新增表单，`reader_no` 只读 |
| 办证 | `POST /cards` | 二次确认；无有效证才可点，已有证则按钮置灰并 tooltip 说明（BR-001） |
| 删除 | `DELETE /readers/{id}` | 二次确认（逻辑删除）；有在借或有未缴罚款时**禁止**，按钮置灰 + 原因 |

### 3.5 状态与验收

- 空态："还没有读者，点击右上角新增读者"。
- 验收：分页/搜索/分类筛选正确；新增后列表可见；重复 `reader_no` 提示"编号已存在"；删除后默认列表不显示、`include_deleted` 后可查。

### 3.6 依赖接口

`GET /readers`（分页+筛选）、`GET /readers/{id}`、`PUT /readers/{id}`、`DELETE /readers/{id}`、`POST /cards`（已有）。仅 `POST /readers` 存在。

---

## 4. `/cards` 借阅证管理（T33 · 仅管理员）

### 4.1 列表

| 列 | 字段 | 说明 |
| --- | --- | --- |
| 证号 | `card_no` | `C2026000001`，可复制 |
| 读者 | `reader_no` / `name` | 两行显示 |
| 状态 | `status` | `StatusTag`（§1.4） |
| 办理日期 | `issued_at` | `YYYY-MM-DD` |
| 状态变更日期 | `updated_at` | `YYYY-MM-DD` |
| 操作 | — | 挂失 / 冻结 / 恢复 / 补办 / 注销 |

### 4.2 筛选

关键词（`card_no` / `reader_no` / 姓名）、状态（4 项 + 全部）、办理日期区间。

### 4.3 操作语义（⚠️Q3：需 A/B 定"注销"落哪个字段）

| 操作 | 语义 | 后端落库 | 可逆 |
| --- | --- | --- | --- |
| 挂失 | 读者报失，禁止借阅 | `status=CANCELLED`→否；应为 `LOST` | 可（补办后新证） |
| 冻结 | 违规/欠费暂冻结 | `status=FROZEN` | 可（恢复为 ACTIVE） |
| 恢复 | 冻结/挂失→正常 | `status=ACTIVE` | — |
| 补办 | 挂失/注销后办新证 | 新 `card_no`，旧证置 `CANCELLED` | — |
| 注销 | 读者离校 | `status=CANCELLED`（`active_reader_id` 变 NULL） | 可重办（生成列保证） |

> 关键约束：`uq_cards_active_reader` 只约束"未删除且未注销"的证，因此**注销必须走 `status=CANCELLED`，不能只置 `deleted=1`**，否则重办会 1062。此点需 A 确认（⚠️Q3）。

### 4.4 交互

- 行操作按当前状态显隐：`ACTIVE` → 挂失/冻结/注销；`LOST`/`FROZEN` → 恢复/补办/注销；`CANCELLED` → 补办。
- 全部操作二次确认，确认框内展示证号+读者姓名。
- 办证入口在 `/readers` 行内，本页提供"按读者号办证"的快捷入口（输入 `reader_no` → 查读者 → 确认办证）。

### 4.5 依赖接口

`GET /cards`、`PATCH /cards/{id}`（状态变更）、`POST /cards/{id}/reissue`、`DELETE /cards/{id}`（注销）——**全部需新建**，仅 `POST /cards` 存在。

---

## 5. `/titles` 图书编目（T34 · 馆员/管理员）

### 5.1 结构：标题列表 + 副本抽屉（主从）

**标题列表**

| 列 | 字段 | 说明 |
| --- | --- | --- |
| 书名 | `title` | 加粗，点击打开副本抽屉 |
| 作者 | `authors` | 空 `—` |
| ISBN | `isbn` | 等宽字体 |
| 出版社 | `publisher` | 空 `—` |
| 分类号 | `category_code` | 空 `—` |
| 类型 | `item_type` | `tag` 中文 |
| 副本数 / 可借 | `item_count` / `available_count` | `5 / 3`；可借 0 时标红 |
| 操作 | — | 编辑 / 副本 / 删除 |

**筛选**：关键词（书名/作者）、ISBN、分类号、`item_type`。

**新增/编辑标题表单**：`title`✅、`authors`（可空但建议必填）、`isbn`、`publisher`、`category_code`、`item_type`✅（决定罚款规则取值，编辑时**锁定不可改**，否则历史罚款口径漂移）。

### 5.2 副本抽屉

| 列 | 字段 | 说明 |
| --- | --- | --- |
| 条码 | `barcode` | 全局唯一 |
| 状态 | `status` | `StatusTag` |
| 馆藏位置 | `location` | 如 `A-01-01` |
| 语言 | `language` | 中文/外文，空 `—` |
| 版次/期号 | `edition` / `issue_no` | 按 `item_type` 二选一显示 |
| 导师/单位/学位 | `advisor` / `awarding_unit` / `degree` | 仅 `THESIS` 显示 |
| 操作 | — | 剔旧（逻辑删除） |

**新增副本表单**（按 `item_type` 动态字段）

| 字段 | 必填 | 显示条件 | 校验 |
| --- | --- | --- | --- |
| `barcode` | ✅ | 全部 | ≤32 位；重复 → 409 "条码已存在" |
| `location` | ✅ | 全部 | ≤64 字 |
| `item_type` | ✅ | 全部 | **继承标题的 `item_type`，只读** |
| `language` | ❌ | BOOK / MAGAZINE | CHINESE/FOREIGN |
| `edition` | ❌ | BOOK | ≤32 字 |
| `issue_no` | ❌ | MAGAZINE | ≤32 字，格式建议 `YYYY-MM` |
| `advisor` / `awarding_unit` / `degree` | ❌ | THESIS | — |

### 5.3 删除规则

- 删除标题：有未删除副本 → 后端 409（`FK_CONSTRAINT` 或业务码），前端行内提示"该标题下有 N 个副本，请先剔旧全部副本"。
- 剔旧副本：在借 / 已预约 → 按钮置灰 + tooltip（"副本在借，不能剔旧"）。

### 5.4 依赖接口

`GET /titles`（已有，需补 `item_count`/分页字段）、`GET /titles/{id}`、`PUT /titles/{id}`、`DELETE /titles/{id}`、`GET /titles/{id}/items`、`POST /titles/{id}/items`（已有）、`DELETE /items/{id}`。

---

## 6. `/catalog` 馆藏检索（T34 · 全部角色）

### 6.1 结构

- 搜索区：关键词（书名/作者/ISBN 合并一个框）+ 分类号 + 类型下拉 + "只看可借"开关。
- 结果：**卡片网格**（3–4 列，响应式），卡片含：书名、作者、出版社、类型 tag、`可借 3 / 共 5`、位置按钮"查看馆藏"。
- 卡片底部操作：**读者** → "预约"；**馆员/管理员** → "查看副本"（跳 `/titles` 抽屉）。

### 6.2 交互细节

| 场景 | 行为 |
| --- | --- |
| 可借数 = 0 | 卡片右上角灰标"暂无可借"；预约按钮可用（若已预约则显示"已预约"） |
| 点击预约 | 二次确认 → `POST /reservations` → 成功提示"预约成功，排队第 N 位" |
| 预约失败 | 按 §1.5 展示：已有可借副本 / 已达 3 个 / 已预约过 |
| 卡片点击 | 打开详情抽屉：书目信息 + 副本清单（条码/状态/位置）+ 预约排队人数 |

### 6.3 依赖接口

`GET /titles`（已有，需 `available_count`）、`GET /titles/{id}`、`GET /titles/{id}/items`、`POST /reservations`（已有）。**读者预约**：现 `ReserveRequest.reader_id` 可空（读者取自身），需 B 确认 JWT 后由 token 解析（⚠️Q1 认证相关）。

---

## 7. `/circulation` 借还工作台（T35 · 馆员/管理员）· 关键路径

### 7.1 布局（左右两栏，单屏完成，≤3 步）

```
┌───────────────────────────────┬─────────────────────────────────┐
│ ① 读者区                       │ ② 图书区                        │
│ [借阅证号/学号 ____] [查询]      │ [条码 ______] [查询]            │
│ ┌ 读者卡片 ────────────────┐   │ ┌ 副本卡片 ──────────────────┐  │
│ │ 张三 2024001  本科生      │   │ │ 软件工程 · 第2版            │  │
│ │ 证 C20260001 [正常]       │   │ │ 条码 B00012  A-01-01 [可借] │  │
│ │ 额度 3/5  逾期 0  预约 1  │   │ │ 作者 张三  类型 中文图书     │  │
│ └──────────────────────────┘   │ └────────────────────────────┘  │
│ [借出]  ← ③ 一次点击            │ ③ 还书列表（仅读者区有数据时）   │
└───────────────────────────────┴─────────────────────────────────┘
```

1. 输证号 → 回车 → 展示读者卡片（姓名/分类/证状态/额度/在借/逾期/有效预约）
2. 扫条码 → 回车 → 展示副本卡片（书名/作者/位置/状态）
3. 点"借出" 或 在还书列表点"归还"

### 7.2 读者卡片字段与判定

| 展示 | 来源 | 异常表现 |
| --- | --- | --- |
| 姓名 / 读者号 | `name` / `reader_no` | — |
| 读者分类 | `reader_category` 中文 | — |
| 借阅证 | `card_no` + `card_status` | 非 ACTIVE → 证标红 + "不能借阅"横幅 |
| 额度 | `active_count / max_books` | 已满 → 进度条红 + 借出按钮禁用 |
| 逾期 | `overdue_count`（含天数最大一条） | >0 → 红色告警条"有 1 本逾期 12 天，请先归还" |
| 预约 | `active_reservations` | 仅展示，不影响借书 |
| 未缴罚款 | `unpaid_amount` | 展示金额，不阻断（Q7 裁决：不阻断借阅） |

### 7.3 借出流程

```
POST /loans { reader_id, barcode }
  → 201 { loan_id, item_barcode, due_date, operator_id }
  → 成功：Toast "借出成功，应还日期 2026-12-29"；读者卡片额度 +1；副本卡状态→在借；输入框清空并聚焦条码框
  → 失败：按 §1.5 展示原因；按钮恢复可用
```

### 7.4 归还流程

- 读者查询成功后，右侧下方显示"在借记录"列表（`GET /loans?reader_id=&status=ACTIVE`），列：条码、书名、借出日、应还日、状态、操作（归还）。
- 点击归还 → 二次确认 → `POST /loans/{loan_id}/return { reader_id }`。
- 返回 `{ returned_at, overdue_days, fine_amount, fine_status, item_disposition }`：
  - `fine_amount > 0` → **结果弹窗**展示"逾期 12 天，产生罚款 ¥2.40（未缴）"；
  - `item_disposition` 为 `RESERVED_TO:x` → 提示"已为预约读者保留"；
  - 刷新读者卡片额度与在借列表。

### 7.5 异常与边界

| 场景 | 前端行为 |
| --- | --- |
| 条码不存在 | "未找到该条码，请核对"（不弹窗，行内红字） |
| 证号不存在 | "未找到该读者证号" |
| 读者证非正常 | 读者卡正常展示，借出按钮禁用 + 原因 tooltip |
| 连续操作 | 借出/归还按钮请求中禁用；成功后清空输入 |
| 快捷键 | 两个输入框支持回车提交，焦点自动切换（扫码枪场景） |

### 7.6 依赖接口（关键路径，B 需优先）

- `GET /readers/by-card/{card_no}` 或 `GET /cards?card_no=` → 读者+额度+逾期聚合（**需新建，见缺口 G-03**）
- `GET /items/by-barcode/{barcode}` → 副本+书名（**需新建**）
- `POST /loans`（已有，但入参是 `reader_id`，需先换证号→id）
- `POST /loans/{loan_id}/return`（已有）
- `GET /loans?reader_id=&status=ACTIVE`（已有查询，需补 `total`）

---

## 8. `/loans` 借阅记录（T36 · 全部，读者仅本人）

### 8.1 列表

| 列 | 字段 | 说明 |
| --- | --- | --- |
| 借阅号 | `loan_id` | — |
| 读者 | `reader_no` / `name` | 读者登录时隐藏此列 |
| 图书 | `item_barcode` / `title` | 条码 + 书名两行；`title` 现 DTO 缺失（G-07b） |
| 借出日 | `borrowed_at` | — |
| 应还日 | `due_date` | 逾期时红色 + "逾期 N 天" |
| 归还日 | `returned_at` | 空显示 `—` |
| 状态 | `status` + `is_overdue` | `StatusTag`；逾期优先显示红"逾期" |
| 罚款 | `fine_amount` / `fine_status` | `¥2.40 未缴`；无罚款显示 `—` |
| 操作 | — | 馆员：归还；全部：详情 |

### 8.2 筛选

关键词（读者姓名/读者号/条码/书名）、状态（在借/已还/逾期）、借出日期区间、应还日期区间。

### 8.3 读者视角

- 同一页面，`role=READER` 时：隐藏"读者"列与筛选中的读者条件；只能看本人（后端按 token 强制）；页头显示"我的借阅"。

### 8.4 依赖接口

`GET /loans`（已有，需全量分页+筛选+`reader_no`/`name`/`title` 字段）、`GET /loans/{id}`、`POST /loans/{loan_id}/return`（已有）。

---

## 9. `/reservations` 预约管理（T36 · 全部，读者仅本人）

### 9.1 列表

| 列 | 字段 | 说明 |
| --- | --- | --- |
| 预约号 | `id` | — |
| 读者 | `reader_no` / `name` | 读者登录隐藏 |
| 图书 | `title` / `authors` | — |
| 排队位次 | `queue_position` | 由视图 `ROW_NUMBER` 计算（A 的 T22），非持久化 |
| 状态 | `status` | `StatusTag` |
| 预约时间 | `created_at` | `YYYY-MM-DD HH:mm`（FIFO 依据） |
| 到书时间 | `ready_at` | 空 `—` |
| 保留截止 | `expire_at` | `READY` 时倒计时显示"剩 2 天 4 小时"，过期标红 |
| 操作 | — | 取消；馆员：确认借出（跳工作台并带入条码） |

### 9.2 状态与操作

| 当前状态 | 可操作 |
| --- | --- |
| WAITING | 取消（二次确认） |
| READY | 取消 / 确认借出（馆员，跳 `/circulation?barcode=`） |
| FULFILLED / CANCELLED | 只读 |

- 取消后允许重新预约（`active_key` 生成列保证）——**验收点**：取消→再约成功。
- 到期释放由前端不实现（A 的事件 T26 / B 的接口 T17 触发），页面只展示 `expire_at`。

### 9.3 依赖接口

`GET /reservations`（需新建，含 `queue_position`、`title`、`reader_*`）、`POST /reservations/{id}/cancel`（需新建）、`POST /reservations`（已有）。

---

## 10. `/fines` 罚款管理（T36 · 馆员/管理员）

### 10.1 列表

| 列 | 字段 | 说明 |
| --- | --- | --- |
| 罚款号 | `fine_id` | — |
| 读者 | `reader_no` / `name` | 现 DTO 缺（G-09a） |
| 借阅号 | `loan_id` | 可点击跳 `/loans?loan_id=` |
| 图书类型 | `item_type` | 中文 tag |
| 逾期天数 | `overdue_days` | — |
| 日单价 | `daily_rate` | `¥0.20/天` |
| 金额 | `amount` | `¥2.40`，加粗 |
| 状态 | `status` | `StatusTag` |
| 生成时间 | `created_at` | — |
| 缴纳时间 | `paid_at` | 空 `—` |
| 操作 | — | 缴纳（仅 UNPAID） |

### 10.2 汇总条

页面顶部：未缴笔数 / 未缴总额 / 本月已缴总额（需接口支持的聚合，或前端按筛选结果汇总——**建议后端给**，见 G-09c）。

### 10.3 缴纳

- 单笔：`POST /fines/{id}/pay` → 二次确认（展示金额与读者）→ 成功置 `PAID` + `paid_at`。
- 批量：勾选多行 → "批量缴纳" → 累计金额确认 → 逐笔调用（失败则该笔标红并汇总提示）。
- 幂等：已 `PAID` 的行不显示按钮；并发时后端返回 409 则刷新行。

### 10.4 依赖接口

`GET /fines`（已有，需全量+分页+读者信息）、`POST /fines/{id}/pay`（需新建）、`POST /fines/calculate`（已有）。

---

## 11. `/policies` 规则配置（T37 · 管理员）

### 11.1 借阅规则 Tab（5 行固定，按 reader_category）

| 列 | 字段 | 控件 |
| --- | --- | --- |
| 读者分类 | `category` | 只读中文 |
| 借阅上限 | `max_books` | `el-input-number` ≥1 |
| 借阅期限 | `loan_days` | `el-input-number` ≥1 |
| 最后更新 | `updated_at` | 只读 |
| 操作 | — | 行内"保存"（仅该行） |

### 11.2 罚款规则 Tab（5 行固定，按 item_type）

| 列 | 字段 | 控件 |
| --- | --- | --- |
| 类型 | `item_type` | 只读中文 |
| 日罚金 | `daily_rate` | `el-input-number` ≥0，精度 2，单位"元/天" |
| 封顶 | `cap` | `el-input-number` ≥0，默认 50.00，单位"元" |
| 最后更新 | `updated_at` | 只读 |
| 操作 | — | 行内"保存" |

### 11.3 交互

- 单元格修改后该行出现"未保存"标记；离开页面前 `beforeRouteLeave` 提示。
- 保存成功 Toast"已保存，仅对新借阅生效"（Q11 口径）。
- 取消按钮回滚为上次值。

### 11.4 依赖接口

`GET /policies/borrow-rules`、`GET /policies/fine-rules`（需新建）、`PUT /policies/borrow-rules`、`PUT /policies/fine-rules`（已有）。

---

## 12. `/admins` 管理员管理（T37 · 管理员）

### 12.1 列表

| 列 | 字段 |
| --- | --- |
| 工号 | `staff_no` |
| 姓名 | `name` |
| 角色 | `role`（图书管理员 / 系统管理员）⚠️Q7 |
| 创建时间 | `created_at`（现 DTO 缺） |
| 操作 | 删除 / 重置密码 |

### 12.2 新增表单

`staff_no`✅（唯一）、`name`✅、`password`✅（≥6 位，bcrypt 由后端处理，**前端不加密**）、`role`（LIBRARIAN / SYSTEM_ADMIN，⚠️Q7 是否允许前端选）。

### 12.3 交互

- 删除：二次确认；不能删除自己（后端 403 或前端禁用）；逻辑删除。
- 重置密码：弹出新密码输入 → `PATCH /admins/{id}/password`（需新建，⚠️Q7 是否需要）。

### 12.4 依赖接口

`GET /admins`（需新建）、`POST /admins`（已有，需加 `password`/`role`）、`DELETE /admins/{id}`（需新建）。

---

## 13. `/me` 个人中心（T37 · 读者）

### 13.1 结构：顶部身份卡 + 4 个 Tab

**身份卡**：姓名、读者号、分类、注册日期、借阅证号+状态、额度 `3/5`、逾期数、未缴罚款金额（四项红黄绿标识）。

**Tab 1 我的借阅**：列 条码、书名、借出日、应还日、状态（在借/逾期/已还）、操作（无，读者不能自助还书——馆员代理）。
**Tab 2 我的预约**：列 书名、预约时间、排队位次、状态、保留截止、操作（取消）。
**Tab 3 我的罚款**：列 借阅号、类型、逾期天数、金额、状态、生成/缴纳时间；`UNPAID` 行提示"请到馆缴纳"（读者不能自助缴费，FR-015）。
**Tab 4 我的借阅证**：证号、状态、办理日期、状态变更日期、历史证列表（已注销）。

### 13.2 依赖接口

`GET /readers/me`（或 `GET /auth/me` 返回读者档案）、`GET /loans?reader_id=me`（已有）、`GET /reservations?reader_id=me`（需新建）、`GET /fines?reader_id=me`（已有）、`GET /cards?reader_id=me`（需新建）。

---

## 14. `/system` 系统工具（T38 · 管理员）

### 14.1 四个区块（Tab 或卡片）

**① CSV 导入**

| 项 | 说明 |
| --- | --- |
| 目标 | 读者 / 馆藏副本（两个入口） |
| 模板下载 | `GET /admin/import/template?target=readers` → 下载 `readers_template.csv` |
| 上传 | `el-upload`，`accept=".csv"`，≤5MB，前置校验扩展名与表头 |
| 提交 | `POST /admin/import/readers`（multipart）→ 返回批次结果 |
| 结果 | 成功/失败行数 + 错误明细表格（行号、字段、原因），可下载错误报告 |

**② 数据导出**：借阅记录/罚款/读者 CSV 导出（`GET /admin/export/{target}`，⚠️Q8 是否本期做）。

**③ 导入历史**：`GET /admin/import/logs` 列表（批次、目标表、总/成功/失败行、状态、时间），点击看 `error_report`。

**④ SQL 演示**：只读页面，展示 A 的视图/存储过程演示查询（硬编码 SQL 文本 + "执行"按钮调演示接口），用于答辩演示。⚠️Q9：执行通道（`POST /system/demo-sql` 有注入风险，建议只做**白名单存储过程调用**或纯静态展示）。

### 14.2 依赖接口

`GET /admin/import/template`、`POST /admin/import/readers`、`POST /admin/import/items`、`GET /admin/import/logs`（均需新建，B 的 T21）。

---

## 15. Mock 数据结构（页面开工即用，字段与 §1.3 一致）

```jsonc
// GET /titles?page=1&size=20  →  { items, total, page, size }
{ "total": 30, "page": 1, "size": 20, "items": [
  { "title_id": 10, "title": "软件工程", "authors": "张三", "isbn": "9787111558422",
    "publisher": "机械工业出版社", "category_code": "TP311",
    "item_type": "CHINESE_BOOK", "available_count": 2, "item_count": 5 } ] }

// GET /loans?status=ACTIVE
{ "total": 80, "page": 1, "size": 20, "items": [
  { "loan_id": 1001, "reader_id": 1, "reader_no": "2024001", "reader_name": "张三",
    "item_barcode": "B00012", "title": "软件工程", "borrowed_at": "2026-11-01",
    "due_date": "2026-12-01", "returned_at": null, "status": "ACTIVE",
    "is_overdue": false, "fine_amount": 0.00, "fine_status": null } ] }

// GET /fines?status=UNPAID
{ "total": 12, "page": 1, "size": 20, "items": [
  { "fine_id": 3001, "loan_id": 1001, "reader_id": 1, "reader_name": "张三",
    "item_type": "CHINESE_BOOK", "overdue_days": 12, "daily_rate": 0.20,
    "amount": 2.40, "status": "UNPAID", "created_at": "2026-11-29T10:00:00" } ] }

// GET /readers/by-card/C2026000001 （工作台读者卡）
{ "reader_id": 1, "reader_no": "2024001", "name": "张三",
  "reader_category": "UNDERGRADUATE", "card_no": "C2026000001", "card_status": "ACTIVE",
  "max_books": 5, "active_count": 2, "overdue_count": 0, "max_overdue_days": 0,
  "active_reservations": 1, "unpaid_amount": 2.40 }

// POST /loans/1001/return
{ "returned_at": "2026-11-29", "overdue_days": 12, "fine_amount": 2.40,
  "fine_status": "UNPAID", "item_disposition": "AVAILABLE" }
```

---

## 16. 待确认问题（汇总，按需要人分组）

| 编号 | 问题 | 需要谁 | 影响 | D 的默认假设 |
| --- | --- | --- | --- | --- |
| Q1 | `/stats/*` 是否按角色裁剪数据？读者 Token 调全馆统计是否 403？ | **B** | 仪表盘读者视图 | 接口按角色裁剪，前端只做区块显隐 |
| Q2 | 列表统一封装 `{items,total,page,size}` 是否对所有列表生效？ | **B** | 所有列表页分页 | 全部改统一封装 |
| Q3 | 借阅证"注销"落 `status=CANCELLED` 还是 `deleted=1`？ | **A/B** | 借阅证页、重办流程 | 用 `status=CANCELLED`（生成列要求） |
| Q4 | 团队文档"14 个页面"与 13 条路由的差异 | **组长** | 交付范围 | 13 条路由，差的是登录页 |
| Q5 | 馆员是否可只读查看规则页？ | **B/组长** | 菜单与路由守卫 | 不可（仅管理员） |
| Q6 | `grade`/`department` 是否后端强校验？ | **A/B** | 读者表单校验 | 前端按分类强校验，后端宽松 |
| Q7 | 管理员新增是否允许前端选 `role`？是否需要重置密码？ | **B** | 管理员页 | 允许选角色；重置密码列为可选 |
| Q8 | 导出接口本期是否实现？ | **B** | 系统工具页 | 先做导入，导出列为 P2 |
| Q9 | SQL 演示页的执行通道 | **A/B** | 系统工具页 | 只做只读展示 + 白名单存储过程调用 |

---

## 17. 变更记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-11-29 | 首版（D1），13 页字段/筛选/操作/状态/接口依赖；列 9 个待确认项 |
