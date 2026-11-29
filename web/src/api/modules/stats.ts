import { http } from '@/api/client'

/**
 * 统计接口（B 的 T20，契约 docs/api/T10-接口契约-v1.md §5.9）。
 * 注意：READER 访问任一统计接口返回 403，页面需按角色处理。
 */
export interface StatsOverview {
  reader_count: number
  title_count: number
  item_count: number
  available_item_count: number
  active_loans: number
  today_borrowed: number
  today_returned: number
  overdue_loans: number
  unpaid_fines: number
  unpaid_amount: number
  waiting_reservations: number
  ready_reservations: number
  generated_at: string
}

export interface TrendPoint {
  date: string
  borrowed: number
  returned: number
}

export interface TopBook {
  title_id: number
  title: string
  authors?: string | null
  item_type: string
  borrow_count: number
}

export interface CategoryStat {
  item_type: string
  borrow_count: number
}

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

export function fetchOverview(): Promise<StatsOverview> {
  return http.get<StatsOverview>('/stats/overview')
}

export function fetchTrend(days = 30): Promise<TrendPoint[]> {
  return http.get<TrendPoint[]>('/stats/trend', { params: { days } })
}

export function fetchTopBooks(limit = 10): Promise<TopBook[]> {
  return http.get<TopBook[]>('/stats/top-books', { params: { limit } })
}

export function fetchCategories(): Promise<CategoryStat[]> {
  return http.get<CategoryStat[]>('/stats/categories')
}

export function fetchOverdue(limit = 10): Promise<OverdueRow[]> {
  return http.get<OverdueRow[]>('/stats/overdue', { params: { limit } })
}
