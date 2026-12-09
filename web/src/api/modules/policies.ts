import { http } from '@/api/client'

/**
 * 规则配置接口（B 的 T19，契约 `docs/api/T10-接口契约-v1.md` §5.7）。
 *
 * 响应均为数组（5 条固定行）；PUT 单条 upsert，金额单位「元」。
 * Q11 口径：规则只对**未来**借阅/罚款生效，历史记录保留生成时的快照。
 */
export interface BorrowPolicy {
  category: string
  max_books: number
  loan_days: number
  updated_at: string | null
}

export interface FineRule {
  item_type: string
  daily_rate: number
  cap: number
  updated_at: string | null
}

export function getBorrowPolicies(): Promise<BorrowPolicy[]> {
  return http.get<BorrowPolicy[]>('/policies/borrow-rules')
}

export function getFineRules(): Promise<FineRule[]> {
  return http.get<FineRule[]>('/policies/fine-rules')
}

export function saveBorrowPolicy(payload: BorrowPolicy): Promise<BorrowPolicy> {
  return http.put<BorrowPolicy>('/policies/borrow-rules', {
    category: payload.category,
    max_books: payload.max_books,
    loan_days: payload.loan_days,
  })
}

export function saveFineRule(payload: FineRule): Promise<FineRule> {
  return http.put<FineRule>('/policies/fine-rules', {
    item_type: payload.item_type,
    daily_rate: payload.daily_rate,
    cap: payload.cap,
  })
}
