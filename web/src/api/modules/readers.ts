import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 读者接口（B 的 T13，契约 `docs/api/T10-接口契约-v1.md` §5.1）。
 *
 * 分页/筛选参数与后端 `ReaderService.search` 对齐；响应统一 `Page<ReaderListItem>`。
 * 金额一律「元」（float），日期为 `YYYY-MM-DD` 字符串，`deleted` 为 0/1。
 */
export type ReaderCategory =
  | 'JUNIOR_COLLEGE'
  | 'UNDERGRADUATE'
  | 'POSTGRADUATE'
  | 'DOCTORAL'
  | 'TEACHER'

export type CardStatus = 'ACTIVE' | 'LOST' | 'FROZEN' | 'CANCELLED'

export interface ReaderListItem {
  reader_id: number
  reader_no: string
  name: string
  reader_category: ReaderCategory
  contact: string | null
  grade: string | null
  department: string | null
  registered_at: string
  deleted: number
  card_no: string | null
  card_status: CardStatus | null
  active_count: number
  max_books: number
  overdue_count: number
  max_overdue_days: number
  unpaid_amount: number
  active_reservations: number
}

export interface CardBrief {
  card_no: string
  status: CardStatus
  issued_at: string
}

export interface ActiveLoanView {
  loan_id: number
  item_barcode: string
  title: string
  borrowed_at: string
  due_date: string
}

export interface ReaderDetail extends ReaderListItem {
  loan_days: number
  card: CardBrief | null
  active_loans: ActiveLoanView[]
}

/** 借还工作台读者卡（T35 使用，先随 readers 模块一起交付）。 */
export interface ReaderWorkbenchCard {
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
  has_overdue: boolean
}

export interface ReaderQuery {
  page: number
  size: number
  keyword?: string
  reader_category?: ReaderCategory | ''
  /** 含 `NONE`：未持有效证 */
  card_status?: CardStatus | 'NONE' | ''
  has_overdue?: boolean
  include_deleted?: boolean
}

export interface ReaderCreatePayload {
  reader_no: string
  name: string
  reader_category: ReaderCategory
  contact?: string | null
  grade?: string | null
  department?: string | null
}

/** 编辑只允许改这四项；`reader_no` / `reader_category` 由后端保持不可变。 */
export interface ReaderUpdatePayload {
  name?: string
  contact?: string | null
  grade?: string | null
  department?: string | null
}

export function listReaders(params: ReaderQuery): Promise<Page<ReaderListItem>> {
  return http.get<Page<ReaderListItem>>('/readers', { params })
}

export function getReader(readerId: number): Promise<ReaderDetail> {
  return http.get<ReaderDetail>(`/readers/${readerId}`)
}

export function createReader(payload: ReaderCreatePayload): Promise<ReaderListItem> {
  return http.post<ReaderListItem>('/readers', payload)
}

export function updateReader(
  readerId: number,
  payload: ReaderUpdatePayload,
): Promise<ReaderDetail> {
  return http.put<ReaderDetail>(`/readers/${readerId}`, payload)
}

export function deleteReader(readerId: number): Promise<void> {
  return http.delete<void>(`/readers/${readerId}`)
}

/** 工作台按证号取读者聚合信息（T35 主用，T33 详情页不用）。 */
export function getReaderByCard(cardNo: string): Promise<ReaderWorkbenchCard> {
  return http.get<ReaderWorkbenchCard>(`/readers/by-card/${encodeURIComponent(cardNo)}`)
}
