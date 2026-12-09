import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 预约接口（B 的 T17，契约 `docs/api/T10-接口契约-v1.md` §5.5）。
 *
 * - 创建：读者本人可省略 `reader_id`（取 token）；馆员/管理员代约必须显式传；
 * - 取消：WAITING / READY 可取消，取消后可再次预约同一标题（生成列 active_key 置空）；
 * - `queue_position` 由后端按 FIFO 动态计算，不持久化。
 */
export interface ReservationItem {
  reservation_id: number
  reader_id: number
  reader_no: string
  reader_name: string
  title_id: number
  title: string
  authors: string | null
  item_type: string
  queue_position: number | null
  status: string
  created_at: string
  ready_at: string | null
  expire_at: string | null
  fulfilled_at: string | null
}

export interface ReservationQuery {
  page: number
  size: number
  keyword?: string
  status?: string
  reader_id?: number
  title_id?: number
}

export interface CreateReservationPayload {
  title_id: number
  reader_id?: number
}

export function listReservations(params: ReservationQuery): Promise<Page<ReservationItem>> {
  return http.get<Page<ReservationItem>>('/reservations', { params })
}

export function listMyReservations(page: number, size: number): Promise<Page<ReservationItem>> {
  return http.get<Page<ReservationItem>>('/reservations/me', { params: { page, size } })
}

export function createReservation(payload: CreateReservationPayload): Promise<ReservationItem> {
  return http.post<ReservationItem>('/reservations', payload)
}

export function cancelReservation(reservationId: number): Promise<void> {
  return http.post<void>(`/reservations/${reservationId}/cancel`)
}

/** 管理端立即释放过期 READY 预约（事件调度降级通道）。 */
export function releaseExpiredReservations(): Promise<{ released: number }> {
  return http.post<{ released: number }>('/reservations/release-expired')
}
