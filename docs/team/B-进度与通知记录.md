# B · 进度与通知记录

| 项 | 内容 |
| --- | --- |
| 记录人 | B（后端 API） |
| 日期 | 2026-11-29（D1） |
| 用途 | 按《任务依赖与状态表》第 4 节模板留痕：完成通知、阻塞声明、前驱核查 |
| 状态口径 | 本文件只做记录；**状态唯一口径仍是 `docs/team/任务依赖与状态表.md`** |

---

## 1. 前驱核查记录（开工前必查）

| 我的任务 | 查询时间 | 前驱任务 | 表中状态 | 结论 |
| --- | --- | --- | --- | --- |
| T10 API 契约冻结 | D1 16:10 | T01 技术选型冻结（组长） | ⬜ | 已由组长口头确认「技术基线已确认」（总览 §4），视为完成，可开工 |
| T11 登录与 JWT 认证 | D1 16:10 | T04 核心 DDL、T05 种子数据（A） | ⬜ | **未完成**（`src/` 无 `password_hash`、无种子账号）→ 不开工 |
| T12 MySQL 错误映射 | D1 16:10 | T06 连接层改造（A） | ⬜ | **未完成**（`db.py` 仍 SQLite）→ 代码可写（软依赖），真库验收待 T06 |

> 说明：表中 T01/T02/T06 仍为 ⬜，但项目骨架与工程明显已存在，应为上游未更新；B 只改自己负责的三行。

---

## 2. 完成通知（T10）

```
【T10 完成】负责人：B
交付物：docs/api/T10-接口契约-v1.md（v1.1 冻结）、docs/api/openapi.json、scripts/export_openapi.py
      代码：src/api/schemas/common.py（Page/PageQuery）、src/api/schemas/errors.py（ErrorCode/ErrorBody）、
            src/api/error_handlers.py（MySQL 映射/400 校验）、src/api/openapi_contract.py、GET /titles 分页参考实现
验收：python -m pytest -q → 273 passed；/docs 与 /openapi.json 与契约一致（无 422）
解锁：@C 的 T29（脚手架 api 层，路径以 v1.1 为准）、@D 的 T32–T38（字段以 v1.1 为准）、@E 的 T40（错误码断言）
请查收，若有问题今天内反馈。
```

**v1.1 相对 v1.0 的破坏性点（C/D 必须知道）**

| 作废（v1.0） | 以 v1.1 为准 |
| --- | --- |
| `PATCH /cards/{id}/status` | `PATCH /cards/{id}` `{status}` |
| `DELETE /titles/{tid}/items/{iid}` | `DELETE /items/{id}` |
| `GET /readers/{id}/loans` 式个人中心 | `GET /loans/readers/me/loans`、`GET /reservations/me`、`GET /fines/me` |
| `/admin/reservations/release-expired` | `POST /reservations/release-expired` |
| `/admin/import/templates/{kind}` | `GET /admin/import/template?target=readers\|items` |
| `GET /admin/export/{kind}`（含 titles） | `GET /admin/export/{loans\|fines\|readers}` |

---

## 3. 进行中声明（T12）

```
【T12 进行中】负责人：B
已完成：MySQL 1062/1451/1452/1213/1205/1048/1406 → 409/400/503 映射；请求校验统一 400；未映射 DB 错 500 且不泄 SQL
验收进度：tests/api/test_error_contract.py 14 项通过（模拟 DBAPI errno）
未完成项：真实 MySQL 下验证（真库连不上，`db.py` 仍 SQLite）
等待：@A 的 T06（连接层改造）——硬依赖，完成后当天可真库回归并转 ✅
```

---

## 4. 阻塞声明（T11）

```
【T11 阻塞】等待 @A 的 T04（`password_hash` 列、`import_logs`/`paid_at`）、T05（三角色种子账号）
依赖性质：硬依赖（表结构 + 种子数据，缺一不可真登录）
我先做：本日已完成 T10/T12；T11 的 bcrypt/JWT 代码**未开工**（按协作规则不擅自绕过）
预计解锁：A 标记 T04/T05 ✅ 后，我 1 个工作日内交付 T11 并解锁 @C 的 T30
```

---

## 5. 后继影响提醒

| 我的产出 | 下游 | 用途 | 时点 |
| --- | --- | --- | --- |
| T10 契约 v1.1 | C · T29/T31 | `web/src/api` 类型与拦截器、`ProTable` 的 `Page<T>` | D1 下班前 |
| T10 契约 v1.1 | D · T32–T38 | 14 个页面的字段与状态枚举；工作台 3 个 P0 接口 | D1 下班前 |
| T10 契约 v1.1 | E · T40 | 错误断言（400 而非 422）、分页 `total` 语义 | D2 |
| T12 错误映射 | C · T30 | 拦截器 `409/503` 分支 | D2 |
| T12 错误映射 | E · T40 | 重复条码 409 / 外键 409 / 锁 503 用例 | D5 |

---

## 6. T11 完成通知

```
【T11 完成】负责人：B
交付物：
  接口：POST /api/v1/auth/login、GET /api/v1/auth/me、POST /api/v1/auth/logout
  代码：src/infrastructure/security.py（bcrypt + PyJWT HS256/8h）、
        src/application/auth_service.py、src/infrastructure/repositories/identity_repository.py、
        src/api/routers/auth.py、src/api/schemas/auth.py、dependencies.get_current_claims
  契约：docs/api/T10-接口契约-v1.md §2（已标 ✅）+ openapi.json（17 paths）
验收：pytest tests/integration/api/test_auth_api.py tests/unit/infrastructure/test_security.py → 23 passed（17 接口 + 6 单元）
      全量：295 passed / 3 failed（3 项为 T09 遗留的 circulation 用例，非本任务引入）
行为要点：
  - 三角色登录：admin/admin123（SYSTEM_ADMIN）、lib01/lib123（LIBRARIAN）、2024001/123456（READER）
  - 账号解析顺序 system_admins → librarians → readers；password_hash 为 NULL 的账号不可登录
  - 未携带/过期/伪造 token → 401 UNAUTHORIZED；角色不符 → 403 PERMISSION_DENIED
  - /auth/me 对读者返回 reader_id/reader_no/reader_category/card_no/card_status
解锁：@C 的 T30（登录页与主布局可以真实联调）、@E 的 T40（认证与越权用例）、我的 T13–T15/T19
请查收，若有问题今天内反馈。
```

**给 C 的接口细节**（写 `client.ts` / `auth.ts` 用）：

| 场景 | 请求 | 响应 |
| --- | --- | --- |
| 登录 | `POST /auth/login {account,password}` | `{token,role,id,name}` |
| 首屏身份 | `GET /auth/me` + `Authorization: Bearer` | `{id,role,name,account,staff_no?,reader_id?,reader_no?,reader_category?,card_no?,card_status?}` |
| 退出 | `POST /auth/logout` | `204` |
| 未认证 | 任意受保护接口 | `401 {code:"UNAUTHORIZED"}` → 清 token 跳 `/login` |
| 越权 | 角色不符 | `403 {code:"PERMISSION_DENIED"}` → 跳 `/403` |

> ⚠️ **口径变更**：v1.0 时代"无凭据"返回 403，T11 起改为 **401**。C 的拦截器按 401 跳登录、403 跳无权限，两者不要合并。

---

## 7. T12 完成通知

```
【T12 完成】负责人：B
交付物：src/api/error_handlers.py（1062/1451/1452/1213/1205/1048/1406 映射 + 400 校验 + 5xx 兜底）
验收：tests/api/test_error_contract.py（10 例，模拟 errno）
      tests/integration/infrastructure/test_mysql_errors.py（2 例，真实 MySQL：1062→409 DUPLICATE_KEY、1452→400 FK_CONSTRAINT）
      全量 295 passed
解锁：我的 T13（读者 CRUD 的重复学号 → 409）、@E 的 T40（重复条码/外键/锁冲突用例）
说明：1062 响应带 details.key（如 library_items.uq_items_alive_barcode）、1451 带 details.constraint；
     503 带 Retry-After: 1；不向客户端回显 SQL。
```

---

## 8. 环境提示（全组，重要）

1. **必须用项目 venv**：`library-management-ai\.venv\Scripts\python.exe -m pytest`；
   全局 `python` 缺 `pymysql/cryptography/bcrypt/pyjwt`，直接跑会在 conftest 阶段 ImportError。
2. **测试库不能并发跑**：`library_ms_test` 是单一共享库，conftest 每个用例 `TRUNCATE` 13 张表、
   会话开始还会按 `01_schema.sql` 重建表。两个 pytest 进程同时跑会出现
   `1412 Table definition has changed`、`1062 Duplicate entry`、`2013 Lost connection` 等假失败。
   今天已实测到该现象：同一份代码串行跑 295 passed，与另一进程并行时大面积假红。
   → 建议：E 的 T40/CI 与开发者的本地跑批**排队执行**，或按人分配 `library_ms_test_<代号>` 库。
3. 全量结果（T13 完成后）：**312 passed / 0 failed**。早前出现的 3 个 circulation 失败
   （借阅额度/逾期/封顶）为 T07 遗留与测试库并发干扰所致，环境恢复后已自动消失。

---

## 9. T13 完成通知

```
【T13 完成】负责人：B
交付物：
  接口：GET /readers（分页+筛选）、GET /readers/{id}、POST /readers（含 grade/department）、
        PUT /readers/{id}、DELETE /readers/{id}（仅管理员）、GET /readers/by-card/{card_no}
  代码：src/api/routers/reader.py、src/api/schemas/reader.py、src/application/reader_service.py、
        src/infrastructure/repositories/reader_query_repository.py（批量聚合，避免 N+1）
  契约：docs/api/T10-接口契约-v1.md §5.1 全部标 ✅；openapi.json 19 paths
验收：pytest tests/integration/api/test_reader_crud_api.py tests/integration/api/test_reader_api.py → 18 passed
      全量：312 passed（此前 3 个 circulation 失败已随环境恢复消失）
行为要点：
  - 列表聚合 card_no/card_status/active_count/max_books/overdue_count/max_overdue_days/
    unpaid_amount/active_reservations；card_status 支持 NONE（无有效证）
  - 编辑只改 name/contact/grade/department，reader_no 不可改；**口令哈希不受影响**（有回归用例）
  - 删除为逻辑删除；有在借或未缴罚款 → 409 BUSINESS_RULE_VIOLATION（details.reason=INFLIGHT_BUSINESS）
  - /readers/by-card/{card_no} 返回工作台所需全部额度与状态，注销/冻结的证也可查（前端提示）
解锁：@D 的 T33（读者/借阅证页面可先接读者部分）、@E 的 T40（读者 CRUD 用例）、我的 T16/T21
```

**契约口径统一（影响 C/E）**：业务级唯一键冲突（学号/工号/条码）由 **400 改为 409 `DUPLICATE_KEY`**，
与 MySQL 1062 同口径。已同步修改 3 条旧测试（reader/catalog/admin）。C 的错误提示按 `code` 分支即可，
不用再区分 400/409 两种「已存在」。

---

## 10. T14 完成通知

```
【T14 完成】负责人：B
交付物：
  接口：GET /cards（分页+筛选）、POST /cards（响应升级为 CardItem）、PATCH /cards/{id}、
        POST /cards/{id}/reissue（补办）、DELETE /cards/{id}（注销）
  代码：src/api/routers/card.py、src/api/schemas/card.py、src/application/card_service.py、
        src/infrastructure/repositories/card_query_repository.py、
        src/domain/model/borrow_card.py（restore + updated_at 随状态变更）
  契约：docs/api/T10-接口契约-v1.md §5.2 全部 ✅；openapi.json 21 paths
验收：pytest tests/integration/api/test_card_crud_api.py tests/integration/api/test_card_api.py → 19 passed
      全量：325 passed / 0 failed
落库口径（G-05d 已闭环）：
  - 注销只置 status=CANCELLED，保留 deleted=0；
  - 库表生成列 active_reader_id（CASE WHEN deleted=0 AND status<>'CANCELLED' THEN reader_id END）
    使注销后同一读者可立即重办；已用「注销→重办」「补办」两条用例验证不再撞 uq_cards_active_reader
  - 补办 = 旧证 CANCELLED + 新证 ACTIVE，同一事务；证号冲突自动加 -N 后缀
解锁：@D 的 T33（借阅证页面）、@E 的 T40（借阅证用例）
```

**给 D 的字段**：`CardItem = {card_id, card_no, reader_id, reader_no, reader_name, status, issued_at, updated_at}`；
`PATCH` 只接受 `ACTIVE/LOST/FROZEN`，注销请用 `DELETE`；补办用 `POST /cards/{id}/reissue`，返回**新证**。

---

## 11. T15 完成通知

```
【T15 完成】负责人：B
交付物：
  接口：GET /titles（补 item_count）、GET /titles/{id}、PUT /titles/{id}、DELETE /titles/{id}、
        GET /titles/{id}/items（分页+状态筛选）、POST /titles/{id}/items（响应升级 ItemDetail）、
        DELETE /items/{id}（剔旧）、GET /items/by-barcode/{barcode}（工作台 P0）
  代码：src/api/routers/catalog.py、src/api/routers/items.py（新）、src/api/schemas/catalog.py、
        src/application/catalog_service.py、src/infrastructure/repositories/catalog_query_repository.py、
        src/domain/model/book_title.py（update_bibliographic/deactivate）、
        src/domain/model/library_item.py（deactivate）
  契约：docs/api/T10-接口契约-v1.md §5.3 全部 ✅；openapi.json 24 paths
验收：pytest tests/integration/api/test_catalog_crud_api.py → 12 passed；全量：337 passed / 0 failed
口径：
  - item_type 只在新增时确定，PUT 不接受修改（决定罚款规则取值）；body 里带 item_type 会被忽略
  - 删除标题仍有在藏副本 → 409 FK_CONSTRAINT（details.reason=FK_CONSTRAINT）；需先剔旧副本
  - 剔旧副本：在借/预留 → 409 ITEM_NOT_AVAILABLE；标题下仍有有效预约 → 409 RESERVATION_NOT_ALLOWED
  - GET /titles 现在同时返回 item_count（在藏）与 available_count（可借）
解锁：@D 的 T34（图书/副本/检索页面，含 P0 的按条码查副本）、@E 的 T40、我的 T16/T17/T21
```

**给 D 的字段**：`TitleItem = {title_id, title, authors, isbn, publisher, category_code, item_type, item_count, available_count}`；
`ItemDetail = {item_id, barcode, status, title_id, title, authors, item_type, location, language, edition, issue_no, advisor, awarding_unit, degree, deleted}`。
工作台可直接 `GET /items/by-barcode/{barcode}` 取副本状态与书名。

---

## 12. T16–T21 完成通知（D2 批次，B 的全部任务收尾）

```
【T16–T21 完成】负责人：B
T16 借阅查询与工作台：GET /loans（全量+8 种筛选）、GET /loans/{id}、GET /loans/readers/me/loans（分页）、
  POST /loans 支持 card_no、还书响应补 loan_id/fine_id —— 10 项用例
T17 预约：GET /reservations、GET /reservations/me、POST（响应升级）、POST /{id}/cancel、
  POST /release-expired（管理员，超时释放并顺延）—— 8 项用例
T18 罚款：GET /fines（全量+筛选）、GET /fines/me、GET /fines/summary、POST /{id}/pay（UNPAID→PAID+paid_at，重复缴 409）、
  calculate 响应升级 —— 7 项用例
T19 规则/管理员：GET /policies/borrow-rules、GET /policies/fine-rules、GET /admins（分页）、
  POST /admins（必须带 password，bcrypt 入库、可直接登录）、DELETE /admins/{id} —— 8 项用例
T20 统计：overview / trend / top-books / categories / overdue，读者访问一律 403 —— 6 项用例
T21 导入导出：模板、导入读者/副本（整批事务 + 逐行错误 + import_logs）、导入日志、CSV 导出 —— 9 项用例
验收：新增 48 项用例；全量 385 passed / 0 failed；openapi.json 42 paths；契约 §5.4–§5.10 全部 ✅
解锁：@D 的 T35（工作台，关键路径）/T36/T37/T32/T38、@E 的 T40/T41/T42
```

**口径要点（给 C/D/E）**
- `/loans`：馆员不传 `reader_id` 即全馆；读者 token 强制本人（指定他人 403）；`card_no`/`barcode`/`keyword`/`status`/`overdue_only`/`borrowed_from`/`borrowed_to` 均可组合。
- `/fines`：读者访问返回 403（读者用 `/fines/me`）；`pay` 已缴返回 `409 ALREADY_PAID`。
- `/stats/*`：读者一律 403（全馆数据不下发）。
- `/admins`：`POST` 现在**必须带 password**（≥6 位），新建账号可直接登录；`admin_id` 取代旧 `librarian_id`。

---

## 13. ⚠️ 环境阻塞：`python-multipart` 无法安装（需决策）

- 现象：`pip install python-multipart` 在沙箱下写临时文件被拒（`PermissionError: pip-unpack-*/python_multipart-...whl.metadata`），
  换 `TMPDIR` 到工作区仍被拒；`pip download` 同样失败。无管理员权限，审批通道有限。
- 现状处理：`POST /admin/import/readers|items` 暂改为**原始 CSV 请求体**（`Content-Type: text/csv`，`?filename=`），
  路径/响应/错误语义不变，测试 9 项全绿；`imports.py` 顶部已注明临时性。
- 影响：D 的 `modules/system.ts` 需把 `FormData` 换成 `body: file`（一行）；若能装上依赖，我可在 10 分钟内切回 multipart 并保持契约原样。
- 待决策（三选一）：
  1. 授权我用 `danger-full-access` 重试 pip 安装（会弹审批），并写入 `requirements.txt`；
  2. 保持原始 CSV 体，更新契约 §5.10 与 D 的适配层（推荐，零依赖）；
  3. 由 A/组长在有权限环境装依赖后，我恢复 multipart。

> **2026-11-29 19:20 更新：阻塞已自行解除，上述三个选项无需再选。**
> 我用标准库实现了单文件 multipart 解析（`src/api/multipart.py`，约 80 行，无新依赖），
> 导入接口现已**同时**支持 `multipart/form-data`（字段 `file`，契约标准）与原始 `text/csv`；
> 新增用例 `test_import_readers_multipart`，全量 386 passed。

---

## 14. 待确认项答复（回应 E 的 Q2–Q4）与联调支持包

```
【答复 E 的 4 个待确认项】负责人：B
文档：docs/api/05-待确认项答复与联调速查.md
Q2 导入：整批原子回滚（任一行失败 → 0 行入库 + FAILED 日志 + 逐行 errors）
Q3 逻辑删除：一律 204 无 body（读者/标题/副本/证/管理员）；409 分支见文档
Q4 统计：active_loans 含逾期，overdue_loans ⊂ active_loans；字段名与口径见文档 §3；
   读者访问 /stats/* 一律 403；estimated_fine 暂为 0.0 占位
附带：导入接口已恢复 multipart（TC-083/084 可按契约写；D 的 system.ts 可直接 FormData）
联调支持：同文档 §5 附 8 组 curl（登录/工作台三步/还书/罚款/导入/导出/错误码抽查）
解锁：@E 的 T40（TC-034/046/076–079/083/084 可定稿并执行）、@D 的 T38（导入导出按 FormData 写）
```

**前后端对齐自查**：`web/src/api/modules/*.ts` 共 42 处调用，与 `openapi.json` 42 条路径**无漂移**；
仅 2 处「超集兼容」（分页包装、cancel 返回对象），不需要改代码。详见文档 §6。
