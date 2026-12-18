# D 前端 mock 数据包

| 项 | 内容 |
| --- | --- |
| 编制 | 组员 D（前端业务负责人） |
| 日期 | 2026-11-29（D1） |
| 用途 | C 的 T29 脚手架落地后，前端可**零后端**跑通全部 13 个页面；B 的接口到位后按 §5 逐模块替换 |
| 目录 | `docs/team/D-mock/`（**不放进 `web/`**，避免与 C 的工程结构冲突） |
| 数据口径 | 字段名 = 后端 DTO 字段名；金额单位"元"；日期 `YYYY-MM-DD`；时间 `YYYY-MM-DD HH:mm` |
| 基准日期 | **2026-11-29**（逾期天数、排队位次、保留期均按此日计算，换日期会失真） |

---

## 1. 文件清单

| 文件 | 覆盖接口 | 页面 |
| --- | --- | --- |
| `auth.json` | `POST /auth/login`、`GET /auth/me`、`POST /auth/logout` | 登录、布局、全员 |
| `readers.json` | `GET/POST/PUT/DELETE /readers`、`GET /readers/{id}`、`GET /readers/by-card/{card_no}` | `/readers`、`/circulation` |
| `cards.json` | `GET /cards`、`PATCH /cards/{id}`、`POST /cards/{id}/reissue`、`DELETE /cards/{id}` | `/cards` |
| `catalog.json` | `GET /titles`、`GET /titles/{id}`、`GET /titles/{id}/items`、`POST /titles`、`POST /titles/{id}/items`、`GET /items/by-barcode/{barcode}` | `/titles`、`/catalog`、`/circulation` |
| `circulation.json` | `GET /loans`、`GET /loans/readers/me/loans`、`POST /loans`、`POST /loans/{id}/return` | `/loans`、`/circulation`、`/me` |
| `reservations.json` | `GET /reservations`、`POST /reservations`、`POST /reservations/{id}/cancel` | `/reservations`、`/me` |
| `fines.json` | `GET /fines`、`POST /fines/{id}/pay`、`POST /fines/calculate` | `/fines`、`/me` |
| `config.json` | `GET/PUT /policies/*`、`GET/POST/DELETE /admins`、`GET /admin/import/logs` | `/policies`、`/admins`、`/system` |
| `stats.json` | `GET /stats/overview`、`/trend`、`/top-books`、`/overdue` | `/dashboard` |

每个文件的统一结构：

```jsonc
{
  "module": "readers",              // 模块名
  "endpoints": {                    // 接口 → 标准响应（无参数差异时用这个）
    "list": { "method": "GET", "path": "/api/v1/readers", "body": { /* ... */ } }
  },
  "scenarios": {                    // 命名场景：空态、错误、边界，供页面自测
    "empty": { "status": 200, "body": { "items": [], "total": 0, "page": 1, "size": 20 } },
    "error_duplicate": { "status": 409, "body": { "code": "DUPLICATE_KEY", "message": "…" } }
  }
}
```

---

## 2. 数据关系图（保证跨文件一致）

```
readers(8) 1─1 cards(6)            // R7 未办证、R8 已删除
   │ 1
   ├──< loans(12)  >── library_items(15)  >── book_titles(6)
   │                       │
   ├──< reservations(6) >──┘
   └──< fine_records(3) >── loans
```

| 主键 | 取值 |
| --- | --- |
| reader_id | 1–8（R8 `deleted=1`） |
| card_no | `C2026000001`–`C2026000006` |
| title_id | 10–15 |
| item barcode | `B00011`–`B00016`、`B00021`、`B00031`–`B00034`、`B00041`–`B00043`、`B00051` |
| loan_id | 1001–1015 |
| reservation_id | 2001–2006 |
| fine_id | 3001–3003 |

**关键演示场景（写页面时重点验）**

| 场景 | 数据位置 |
| --- | --- |
| 读者有 1 本逾期 12 天，仍可被工作台查到（借出按钮禁用） | R2 / L1003 / B00013 |
| 借阅证挂失仍可归还（BR-012） | R2 证 `LOST` |
| 无有效证（已注销）的读者 | R5 证 `CANCELLED` |
| 未办证 | R7 无 card |
| 预约 `READY` 且次日到期 | RS2001（expire 2026-11-30） |
| 同一标题三人排队 | title 15：RS2001 READY + RS2002 WAITING（位次 1） |
| 已取消预约（可再约） | RS2005 |
| 未缴罚款 2 笔（合计 5.00） | F3001 2.00、F3003 3.00 |
| 已缴罚款 | F3002 3.20（paid_at 有值） |
| 罚款封顶 | 未在 mock 中构造（需超长逾期），由单测覆盖 |
| 可借数 0 的标题（禁止预约） | title 15 / title 11 / title 14 |
| 逻辑删除的读者（默认列表不出现） | R8 |
| 副本 `RESERVED`（为预约保留） | B00042 |

---

## 3. 使用方式（三选一，按 C 的最终方案）

1. **vite-plugin-mock**：把 `routes` 拍平成 `mock/*.ts`，`path` 直接用 `method + path` 匹配；登录用账号查 `auth.json` 的 `variants`。
2. **MSW**（推荐，类型安全）：`handlers.ts` 里 `http.get('/api/v1/readers', ...)` 返回 JSON。
3. **手写适配器**：`src/api/mock.ts` 按 `import.meta.env.VITE_USE_MOCK` 开关，命中 `path` 直接 `return body`（1 个文件约 60 行，见适配层草案 §3）。

**日期冻结**：mock 里的逾期天数/排队位次是按 2026-11-29 算死的；若演示日不同，改 `D-mock` 里的 `today` 或用固定的 `timeScale`，**不要**在页面里再算一遍（业务计算以后端为准，前端只渲染）。

---

## 4. 不在 mock 范围内的东西

- 真实分页/排序/筛选：mock 只给"筛选后的某一页"，前端不实现本地筛选逻辑（避免假数据掩盖后端缺陷）。
- 并发、事务、唯一键冲突：用 `scenarios` 里的固定错误响应模拟，真实行为交 E（T42）。
- 统计的 30 天全量趋势：只给 7 天样例，够画图；B 的接口来真数据后直接替换。

---

## 5. 替换顺序（B 的接口就绪后）

| 批次 | 模块 | 条件 |
| --- | --- | --- |
| 1 | `auth.json` | B 的 T11 完成（D2）→ 删 mock，接真登录 |
| 2 | `readers.json` + `cards.json` | B 的 T13/T14（D3） |
| 3 | `catalog.json` + `circulation.json` | B 的 T15/T16（D3–D4） |
| 4 | `reservations.json` + `fines.json` | B 的 T17/T18（D4） |
| 5 | `stats.json` + `config.json` | B 的 T19/T20（D5） |
| 6 | `config.json` 的 import 部分 | B 的 T21（D6，可延后） |

> 每换一批，跑一次"字段比对"：mock 的 key 集合必须等于真实响应的 key 集合，缺一个都要记缺陷单，防止"mock 漂移"（团队文档 D-§6 风险 1）。

---

## 6. 变更记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-11-29 | 首版：9 个数据文件、8 位读者/6 证/6 标题/15 副本/14 借阅/6 预约/3 罚款/规则/管理员/统计，含 13 个演示场景 |
