import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 罚款接口（B 的 T18，契约 `docs/api/T10-接口契约-v1.md` §5.6）。
 *
 * - 金额对外「元」两位小数；`amount` 已按规则封顶（BR-004）；
 * - 缴纳：UNPAID → PAID，写 `paid_at`；重复缴纳 409 FINE_ALREADY_PAID；
 * - 汇总用于列表页顶部统计条与仪表盘。
 */
export interface FineItem {
  fine_id: number
  loan_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  item_barcode: string
  title: string
  item_type: string
  overdue_days: number
  daily_rate: number
  amount: number
  status: string
  created_at: string | null
  paid_at: string | null
}

export interface FineQuery {
  page: number
  size: number
  keyword?: string
  status?: string
  reader_id?: number
}

export interface FineSummary {
  month: string
  unpaid_count: number
  unpaid_amount: number
  paid_this_month_count: number
  paid_this_month_amount: number
  generated_at: string
}

export function listFines(params: FineQuery): Promise<Page<FineItem>> {
  return http.get<Page<FineItem>>('/fines', { params })
}

export function listMyFines(page: number, size: number): Promise<Page<FineItem>> {
  return http.get<Page<FineItem>>('/fines/me', { params: { page, size } })
}

export function getFineSummary(): Promise<FineSummary> {
  return http.get<FineSummary>('/fines/summary')
}

export function payFine(fineId: number): Promise<FineItem> {
  return http.post<FineItem>(`/fines/${fineId}/pay`)
}
