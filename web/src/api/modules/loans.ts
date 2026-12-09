import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 借阅流通接口（B 的 T16，契约 `docs/api/T10-接口契约-v1.md` §5.4）。
 *
 * - 借书入参 `reader_id` 与 `card_no` 二选一，工作台直接传扫到的证号；
 * - 还书必须带 `reader_id`（与借阅记录一致，后端做归属校验）；
 * - 列表统一 `Page<LoanItem>`，`total` 为满足条件总数。
 */
export interface LoanItem {
  loan_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  item_barcode: string
  title: string
  item_type: string
  borrowed_at: string
  due_date: string
  returned_at: string | null
  status: string
  is_overdue: boolean
  overdue_days: number
  fine_id: number | null
  fine_amount: number
  fine_status: string | null
  operator_id: number
}

export interface LoanQuery {
  page: number
  size: number
  reader_id?: number
  card_no?: string
  barcode?: string
  keyword?: string
  status?: string
  overdue_only?: boolean
  borrowed_from?: string
  borrowed_to?: string
}

export interface BorrowPayload {
  reader_id?: number
  card_no?: string
  barcode: string
}

export interface BorrowResult {
  loan_id: number
  item_barcode: string
  title: string
  borrowed_at: string
  due_date: string
  operator_id: number
}

export interface ReturnResult {
  loan_id: number
  returned_at: string
  overdue_days: number
  fine_id: number | null
  fine_amount: number
  fine_status: string | null
  item_disposition: string
}

export function listLoans(params: LoanQuery): Promise<Page<LoanItem>> {
  return http.get<Page<LoanItem>>('/loans', { params })
}

export function listMyLoans(page: number, size: number): Promise<Page<LoanItem>> {
  return http.get<Page<LoanItem>>('/loans/readers/me/loans', { params: { page, size } })
}

export function getLoan(loanId: number): Promise<LoanItem> {
  return http.get<LoanItem>(`/loans/${loanId}`)
}

export function borrowBook(payload: BorrowPayload): Promise<BorrowResult> {
  return http.post<BorrowResult>('/loans', payload)
}

export function returnBook(loanId: number, readerId: number): Promise<ReturnResult> {
  return http.post<ReturnResult>(`/loans/${loanId}/return`, { reader_id: readerId })
}
