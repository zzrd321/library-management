import { http } from '@/api/client'
import type { CardStatus } from '@/api/modules/readers'
import type { Page } from '@/types/page'

/**
 * 借阅证接口（B 的 T14，契约 `docs/api/T10-接口契约-v1.md` §5.2）。
 *
 * 全部接口仅 SYSTEM_ADMIN；权限由后端 Controller + 应用服务双重校验。
 * 状态机：ACTIVE ⇄ LOST/FROZEN；CANCELLED 为终态，只能 DELETE（注销）进入，
 * 注销后读者可重新办证（生成列 `active_reader_id` 置空）。
 */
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

export interface CardQuery {
  page: number
  size: number
  keyword?: string
  status?: CardStatus | ''
  reader_no?: string
}

/** PATCH 只接受 ACTIVE / LOST / FROZEN；注销必须走 DELETE。 */
export type CardStatusTarget = Exclude<CardStatus, 'CANCELLED'>

export function listCards(params: CardQuery): Promise<Page<CardItem>> {
  return http.get<Page<CardItem>>('/cards', { params })
}

export function issueCard(readerId: number): Promise<CardItem> {
  return http.post<CardItem>('/cards', { reader_id: readerId })
}

export function updateCardStatus(cardId: number, status: CardStatusTarget): Promise<CardItem> {
  return http.patch<CardItem>(`/cards/${cardId}`, { status })
}

/** 补办：旧证置 CANCELLED，同一事务生成新证；证号冲突时后端自动加 `-N` 后缀。 */
export function reissueCard(cardId: number): Promise<CardItem> {
  return http.post<CardItem>(`/cards/${cardId}/reissue`)
}

/** 注销：置 status=CANCELLED（保留 deleted=0，读者可重办）。 */
export function cancelCard(cardId: number): Promise<void> {
  return http.delete<void>(`/cards/${cardId}`)
}
