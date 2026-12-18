# D1 交付物 · 前端接口适配层草案（给 C · D 自用）

| 项 | 内容 |
| --- | --- |
| 编制 | 组员 D |
| 日期 | 2026-11-29（D1） |
| 目的 | C 的 T29 脚手架一落地，D 就把本文件里的 `types.ts` + `modules/*.ts` 直接填进 `web/src/api/`，实现"页面只依赖函数、不依赖 URL" |
| 边界 | **`client.ts` 由 C 提供**（拦截器、token、401/403 跳转）；**`types.ts` 与 `modules/*.ts` 由 D 维护**；mock 数据在 `docs/team/D-mock/`，落地时由 C 一次性拷进 `web/mock/`（D 不直接改 `web/`，避免与 C 的 T29/T31 抢文件） |
| 配套 | `D-D1-页面原型与字段清单.md`（字段口径）、`D-D1-接口缺口清单-给B.md`（G-xx 编号）、`D-mock/`（数据） |

---

## 1. 先跟 C 对齐 `client.ts` 的契约

D 的模块只调用下面这一个函数，其余（token 注入、401 处理、baseURL）全部由 C 的 axios 实例负责：

```ts
// web/src/api/client.ts —— C 负责实现，D 只依赖这个签名
export interface RequestConfig {
  url: string                 // 相对路径，不含 /api/v1 前缀
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  params?: Record<string, unknown>
  data?: unknown
  signal?: AbortSignal
}

export declare function request<T>(config: RequestConfig): Promise<T>

/** 业务错误：由响应拦截器把 {code,message,details} 转成它再 reject */
export declare class ApiError extends Error {
  code: string                // 'DUPLICATE_KEY' | 'PERMISSION_DENIED' | ...
  status: number              // HTTP 状态码
  details: Record<string, unknown> | null
}
```

C 侧必须保证的 4 条（写进 T31/T30 的验收）：

| # | 行为 |
| --- | --- |
| 1 | `baseURL = '/api/v1'`，开发走 Vite 代理、生产同源，**不硬编码 `localhost:8000`** |
| 2 | 自动加 `Authorization: Bearer <token>`（token 从 Pinia auth store 取） |
| 3 | `401` → 清 token + 跳 `/login`（带 `redirect` 参数）；`403` → 跳 `/403`；`409/400/404/500` → reject `ApiError`（不弹全局提示，由页面决定怎么显示） |
| 4 | 不吞 204（无 body 的 DELETE 返回 `undefined`） |

> 与现状差异：当前后端用 `X-User-Id` 等头，**没有 token**。在 B 的 T11 上线前，C 可在 client 里加临时兜底（`VITE_DEV_IDENTITY=librarian` → 注入 `X-Librarian-Id: 2`），接口一到即删。

---

## 2. `web/src/api/types.ts`（D 维护）

```ts
// ---------- 枚举（与后端 src/domain/common/enums.py 严格一致） ----------
export type Role = 'READER' | 'LIBRARIAN' | 'SYSTEM_ADMIN'
export type ReaderCategory = 'JUNIOR_COLLEGE' | 'UNDERGRADUATE' | 'POSTGRADUATE' | 'DOCTORAL' | 'TEACHER'
export type CardStatus = 'ACTIVE' | 'LOST' | 'FROZEN' | 'CANCELLED'
export type ItemStatus = 'AVAILABLE' | 'BORROWED' | 'RESERVED' | 'UNAVAILABLE'
export type ItemType = 'CHINESE_BOOK' | 'FOREIGN_BOOK' | 'CHINESE_MAGAZINE' | 'FOREIGN_MAGAZINE' | 'THESIS'
export type LoanStatus = 'ACTIVE' | 'RETURNED'
export type ReservationStatus = 'WAITING' | 'READY' | 'CANCELLED' | 'FULFILLED'
export type FineStatus = 'UNPAID' | 'PAID'

// ---------- 通用 ----------
export interface Envelope<T> {
  items: T[]
  total: number
  page: number
  size: number
}
export interface PageQuery {
  page?: number
  size?: number
  keyword?: string
}
export interface ApiErrorShape {
  code: string
  message: string
  details?: Record<string, unknown> | null
}

// ---------- 认证 ----------
export interface LoginPayload { account: string; password: string }
export interface LoginResult { token: string; role: Role; id: number; name: string }
export interface MeResult {
  id: number
  role: Role
  name: string
  account: string
  staff_no?: string
  reader_no?: string
  reader_category?: ReaderCategory
  card_no?: string | null
  card_status?: CardStatus | null
  extra?: Record<string, unknown>
}

// ---------- 读者 ----------
export interface ReaderListItem {
  reader_id: number
  reader_no: string
  name: string
  reader_category: ReaderCategory
  contact: string | null
  grade: string | null
  department: string | null
  registered_at: string
  deleted: 0 | 1
  card_no: string | null
  card_status: CardStatus | null
  active_count: number
  max_books: number
  overdue_count: number
  max_overdue_days: number
  unpaid_amount: number
  active_reservations: number
}
export interface ReaderQuery extends PageQuery {
  reader_category?: ReaderCategory
  card_status?: CardStatus | 'NONE'
  has_overdue?: boolean
  include_deleted?: boolean
}
export interface ReaderDetail extends ReaderListItem {
  loan_days: number
  card: { card_no: string; status: CardStatus; issued_at: string } | null
  active_loans: Array<{ loan_id: number; item_barcode: string; title: string; borrowed_at: string; due_date: string }>
}
export interface ReaderPayload {           // 新增/编辑
  reader_no: string
  name: string
  reader_category: ReaderCategory
  contact?: string | null
  grade?: string | null
  department?: string | null
}
export interface ReaderWorkbenchCard {     // 工作台读者卡（按证号）
  reader_id: number
  reader_no: string
  name: string
  reader_category: ReaderCategory
  card_no: string
  card_status: CardStatus
  max_books: number
  loan_days: number
  active_count: number
  overdue_count: number
  max_overdue_days: number
  active_reservations: number
  unpaid_amount: number
}

// ---------- 借阅证 ----------
export interface CardItem {
  card_id: number
  card_no: string
  reader_id: number
  reader_no: string
  reader_name: string
  status: CardStatus
  issued_at: string
  updated_at: string
}

// ---------- 编目 ----------
export interface TitleItem {
  title_id: number
  title: string
  authors: string | null
  isbn: string | null
  publisher: string | null
  category_code: string | null
  item_type: ItemType
  item_count: number
  available_count: number
}
export interface TitleQuery extends PageQuery { isbn?: string; category_code?: string; item_type?: ItemType }
export interface TitlePayload {
  title: string
  authors?: string | null
  isbn?: string | null
  publisher?: string | null
  category_code?: string | null
  item_type: ItemType
}
export interface ItemDetail {
  item_id: number
  barcode: string
  status: ItemStatus
  title_id: number
  title: string
  authors: string | null
  item_type: ItemType
  location: string | null
  language: 'CHINESE' | 'FOREIGN' | null
  edition: string | null
  issue_no: string | null
  advisor: string | null
  awarding_unit: string | null
  degree: string | null
  deleted: 0 | 1
}
export interface ItemPayload {
  barcode: string
  location: string
  item_type: ItemType
  language?: 'CHINESE' | 'FOREIGN' | null
  edition?: string | null
  issue_no?: string | null
  advisor?: string | null
  awarding_unit?: string | null
  degree?: string | null
}

// ---------- 借阅 ----------
export interface LoanItem {
  loan_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  item_barcode: string
  title: string
  item_type: ItemType
  borrowed_at: string
  due_date: string
  returned_at: string | null
  status: LoanStatus
  is_overdue: boolean
  overdue_days: number
  fine_id: number | null
  fine_amount: number
  fine_status: FineStatus | null
  operator_id: number
}
export interface LoanQuery extends PageQuery {
  reader_id?: number
  status?: LoanStatus
  overdue_only?: boolean
  borrowed_from?: string
  borrowed_to?: string
}
export interface BorrowPayload { reader_id?: number; card_no?: string; barcode: string }
export interface BorrowResult {
  loan_id: number
  item_barcode: string
  title: string
  due_date: string
  borrowed_at: string
  operator_id: number
}
export interface ReturnResult {
  loan_id: number
  returned_at: string
  overdue_days: number
  fine_id: number | null
  fine_amount: number
  fine_status: FineStatus | null
  item_disposition: 'AVAILABLE' | `RESERVED_TO:${number}`
}

// ---------- 预约 ----------
export interface ReservationItem {
  reservation_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  title_id: number
  title: string
  authors: string | null
  item_type: ItemType
  queue_position: number | null
  status: ReservationStatus
  created_at: string
  ready_at: string | null
  expire_at: string | null
  fulfilled_at: string | null
}

// ---------- 罚款 ----------
export interface FineItem {
  fine_id: number
  loan_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  item_barcode: string
  title: string
  item_type: ItemType
  overdue_days: number
  daily_rate: number
  amount: number
  status: FineStatus
  created_at: string | null
  paid_at: string | null
}
export interface FineSummary {
  month: string
  unpaid_count: number
  unpaid_amount: number
  paid_this_month_count: number
  paid_this_month_amount: number
  generated_at: string
}

// ---------- 规则 / 管理员 / 导入 ----------
export interface BorrowPolicy { category: ReaderCategory; max_books: number; loan_days: number; updated_at: string | null }
export interface FineRule { item_type: ItemType; daily_rate: number; cap: number; updated_at: string | null }
export interface AdminItem { admin_id: number; staff_no: string; name: string; role: Role; created_at: string; deleted: 0 | 1 }
export interface ImportLogItem {
  log_id: number
  target_table: string
  file_name: string | null
  total_rows: number
  success_rows: number
  failed_rows: number
  status: 'SUCCESS' | 'PARTIAL' | 'FAILED'
  started_at: string | null
  finished_at: string | null
  errors: Array<{ row: number; field: string; reason: string }>
}

// ---------- 统计 ----------
export interface StatsOverview {
  reader_count?: number
  title_count?: number
  item_count?: number
  available_item_count?: number
  active_loans: number
  today_borrowed?: number
  today_returned?: number
  overdue_loans: number
  unpaid_fines: number
  unpaid_amount: number
  waiting_reservations: number
  ready_reservations?: number
  favorite_category?: ItemType
  generated_at: string
}
export interface TrendPoint { date: string; borrowed: number; returned: number }
export interface TopBook { title_id: number; title: string; authors: string | null; item_type: ItemType; borrow_count: number }
export interface OverdueRow {
  loan_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  item_barcode: string
  title: string
  due_date: string
  overdue_days: number
  estimated_fine: number
}
```

---

## 3. `web/src/api/modules/*.ts`（D 维护，一个模块一个文件）

```ts
// modules/auth.ts
import { request } from '../client'
import type { LoginPayload, LoginResult, MeResult } from '../types'

export const login = (data: LoginPayload) => request<LoginResult>({ url: '/auth/login', method: 'POST', data })
export const me = () => request<MeResult>({ url: '/auth/me' })
export const logout = () => request<void>({ url: '/auth/logout', method: 'POST' })
```

其余模块按下表实现，**函数名固定**（页面只 import 这些名字，B 改路径时只改这里）：

| 文件 | 函数 | 接口 |
| --- | --- | --- |
| `modules/readers.ts` | `listReaders(query)` | `GET /readers` |
| | `getReader(id)` | `GET /readers/{id}` |
| | `createReader(payload)` | `POST /readers` |
| | `updateReader(id, payload)` | `PUT /readers/{id}` |
| | `deleteReader(id)` | `DELETE /readers/{id}` |
| | `getReaderByCard(cardNo)` | `GET /readers/by-card/{card_no}` |
| `modules/cards.ts` | `listCards(query)` | `GET /cards` |
| | `issueCard(readerId)` | `POST /cards` |
| | `patchCardStatus(id, status)` | `PATCH /cards/{id}` |
| | `reissueCard(id)` | `POST /cards/{id}/reissue` |
| | `cancelCard(id)` | `DELETE /cards/{id}` |
| `modules/catalog.ts` | `listTitles(query)` | `GET /titles` |
| | `getTitle(id)` | `GET /titles/{id}` |
| | `createTitle(payload)` | `POST /titles` |
| | `updateTitle(id, payload)` | `PUT /titles/{id}` |
| | `deleteTitle(id)` | `DELETE /titles/{id}` |
| | `listItems(titleId)` | `GET /titles/{id}/items` |
| | `addItem(titleId, payload)` | `POST /titles/{id}/items` |
| | `deleteItem(itemId)` | `DELETE /items/{item_id}` |
| | `getItemByBarcode(barcode)` | `GET /items/by-barcode/{barcode}` |
| `modules/loans.ts` | `listLoans(query)` | `GET /loans` |
| | `listMyLoans(query)` | `GET /loans/readers/me/loans` |
| | `getLoan(id)` | `GET /loans/{id}` |
| | `borrowBook(payload)` | `POST /loans` |
| | `returnBook(loanId, readerId)` | `POST /loans/{loan_id}/return` |
| `modules/reservations.ts` | `listReservations(query)` | `GET /reservations` |
| | `listMyReservations(query)` | `GET /reservations/me` |
| | `createReservation(titleId)` | `POST /reservations` |
| | `cancelReservation(id)` | `POST /reservations/{id}/cancel` |
| `modules/fines.ts` | `listFines(query)` | `GET /fines` |
| | `listMyFines(query)` | `GET /fines/me` |
| | `getFineSummary()` | `GET /fines/summary` |
| | `payFine(id)` | `POST /fines/{id}/pay` |
| | `calculateFine(loanId)` | `POST /fines/calculate` |
| `modules/policies.ts` | `getBorrowPolicies()` | `GET /policies/borrow-rules` |
| | `getFineRules()` | `GET /policies/fine-rules` |
| | `saveBorrowPolicy(payload)` | `PUT /policies/borrow-rules` |
| | `saveFineRule(payload)` | `PUT /policies/fine-rules` |
| `modules/admins.ts` | `listAdmins(query)` | `GET /admins` |
| | `createAdmin(payload)` | `POST /admins` |
| | `deleteAdmin(id)` | `DELETE /admins/{id}` |
| `modules/stats.ts` | `getOverview()` | `GET /stats/overview` |
| | `getTrend(days = 30)` | `GET /stats/trend?days=` |
| | `getTopBooks(limit = 10)` | `GET /stats/top-books?limit=` |
| | `getCategories()` | `GET /stats/categories` |
| | `getOverdue(limit = 10)` | `GET /stats/overdue?limit=` |
| `modules/system.ts` | `downloadTemplate(target)` | `GET /admin/import/template` |
| | `importReaders(file)` | `POST /admin/import/readers` (multipart) |
| | `importItems(file)` | `POST /admin/import/items` (multipart) |
| | `listImportLogs(query)` | `GET /admin/import/logs` |
| | `getDemoQueries()` | `GET /system/demo-queries` |

> 共 40 个函数，与 `D-D1-接口缺口清单` 的 G-xx 一一对应。**B 改一个路径，只改这张表中对应一行**，页面不动。

---

## 4. `web/src/api/mock.ts`（mock 注入，约 60 行）

设计目标：**不改业务代码**即可在"真接口 / mock"之间切换；mock 数据源就是 `docs/team/D-mock/*.json`（落地时拷到 `web/mock/`）。

```ts
// web/src/api/mock.ts
import { request as realRequest } from './client'

import auth from '@mock/auth.json'
import readers from '@mock/readers.json'
import cards from '@mock/cards.json'
import catalog from '@mock/catalog.json'
import circulation from '@mock/circulation.json'
import reservations from '@mock/reservations.json'
import fines from '@mock/fines.json'
import config from '@mock/config.json'
import stats from '@mock/stats.json'

const modules: Record<string, any> = { auth, readers, cards, catalog, circulation, reservations, fines, config, stats }

/** 开关优先级：localStorage > env > 默认 false（接真接口） */
export function useMock(): boolean {
  const ls = localStorage.getItem('USE_MOCK')
  if (ls !== null) return ls === '1'
  return import.meta.env.VITE_USE_MOCK === '1'
}

const toRegex = (p: string) => new RegExp('^' + p.replace(/\{[^}]+\}/g, '[^/]+') + '$')

interface Route { method: string; path: string; body?: unknown; status?: number }

/** 在全部模块里按 method + path 模板找第一个命中 */
function matchRoute(method: string, url: string, params?: Record<string, unknown>): Route | undefined {
  const full = '/api/v1' + url
  for (const mod of Object.values(modules)) {
    for (const ep of Object.values<any>(mod.endpoints ?? {})) {
      if ((ep.method ?? 'GET').toUpperCase() !== method.toUpperCase()) continue
      if (!toRegex(ep.path).test(full)) continue
      // variants：按 scenario / 请求参数挑，页面可用 ?__scenario=xxx 指定
      if (Array.isArray((ep as any).variants)) {
        const want = String(params?.__scenario ?? '')
        const v = (ep as any).variants.find((x: any) => x.scenario === want) ?? (ep as any).variants[0]
        return { method, path: full, body: v.body, status: v.status }
      }
      return { method, path: full, body: ep.body, status: 200 }
    }
  }
  return undefined
}

export async function request<T>(cfg: any): Promise<T> {
  if (!useMock()) return realRequest<T>(cfg)
  await new Promise((r) => setTimeout(r, 120)) // 模拟网络延迟，逼出加载态
  const hit = matchRoute(cfg.method ?? 'GET', cfg.url, cfg.params)
  if (!hit) return Promise.reject(Object.assign(new Error('mock 未命中: ' + cfg.url), { code: 'MOCK_MISS', status: 404 }))
  return structuredClone(hit.body) as T
}
```

页面里统一 `import { request } from '@/api/mock'`（或用 Vite `resolve.alias` 把 `@/api/client` 指向 mock 版本），**切换只需 `localStorage.setItem('USE_MOCK','1')`**。

**场景切换**：如"借书额度已满"，页面自测时传 `params.__scenario = 'error_borrow_limit'`；或在 mock 面板（管理员 `/system` 页加一个调试抽屉）里全局指定。

---

## 5. 字段比对（防 mock 漂移，每次换模块跑一次）

C 的脚手架支持 Node 脚本时，把下面逻辑放 `scripts/field-diff.mjs`；当前无脚手架时用 PowerShell 版手工跑：

```powershell
# 用法：比对 mock 与真实响应的 key 集合（以借阅列表为例）
$mock = (Get-Content docs\team\D-mock\circulation.json -Raw -Encoding UTF8 | ConvertFrom-Json).endpoints.list.body.items[0].PSObject.Properties.Name
$real = (Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/loans?page=1&size=1' -Headers @{ 'X-Librarian-Id' = '2' }).items[0].PSObject.Properties.Name
"仅 mock 有：" + (($mock | Where-Object { $_ -notin $real }) -join ', ')
"仅真接口有：" + (($real | Where-Object { $_ -notin $mock }) -join ', ')
```

判定：两边都为空 → 通过；出现差异 → 记一条缺陷单给 B（或修 mock），**禁止在页面里兼容两套字段**。

---

## 6. 落地顺序（C 的脚手架到位后）

| 步 | 动作 | 产出 |
| --- | --- | --- |
| 1 | C 建 `web/src/api/{client,types,modules,mock}.ts` 骨架 | 目录可 import |
| 2 | D 填 `types.ts` + 11 个模块（本文件 §2/§3） | 40 个函数可调用 |
| 3 | C 拷 `docs/team/D-mock/*.json` → `web/mock/`，配 alias | mock 可跑 |
| 4 | D 按 T33 → T34 → T35 → T36 → T32 → T37 → T38 顺序写页面 | 每页先 moke 后真接口 |
| 5 | B 每交付一个模块，跑 §5 比对，删对应 mock import | 逐模块切真 |

---

## 7. 变更记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-11-29 | 首版：client 契约 4 条、types.ts 全量类型、40 个模块函数签名、mock 注入器、字段比对脚本、落地顺序 |
