import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 图书编目 / 馆藏接口（B 的 T15，契约 `docs/api/T10-接口契约-v1.md` §5.3）。
 *
 * 标题与副本分属 `/titles`、`/items` 两个前缀；`ItemDetail` 已带书名与作者，
 * 供借还工作台「按条码一次取齐」使用，不再二次请求标题。
 */
export interface TitleItem {
  title_id: number
  title: string
  authors: string | null
  isbn: string | null
  publisher: string | null
  category_code: string | null
  item_type: string
  item_count: number
  available_count: number
}

export interface TitleDetail extends TitleItem {
  created_at: string
  reservation_count: number
}

export interface TitleQuery {
  page: number
  size: number
  keyword?: string
  isbn?: string
  category_code?: string
  item_type?: string
}

export interface TitlePayload {
  title: string
  authors?: string | null
  isbn?: string | null
  publisher?: string | null
  category_code?: string | null
  item_type: string
}

export interface ItemDetail {
  item_id: number
  barcode: string
  status: string
  title_id: number
  title: string
  authors: string | null
  item_type: string
  location: string | null
  language: string | null
  edition: string | null
  issue_no: string | null
  advisor: string | null
  awarding_unit: string | null
  degree: string | null
  deleted: number
}

export interface ItemPayload {
  barcode: string
  location: string
  item_type: string
  language?: string | null
  edition?: string | null
  issue_no?: string | null
  advisor?: string | null
  awarding_unit?: string | null
  degree?: string | null
}

export function listTitles(params: TitleQuery): Promise<Page<TitleItem>> {
  return http.get<Page<TitleItem>>('/titles', { params })
}

export function getTitle(titleId: number): Promise<TitleDetail> {
  return http.get<TitleDetail>(`/titles/${titleId}`)
}

export function createTitle(payload: TitlePayload): Promise<TitleItem> {
  return http.post<TitleItem>('/titles', payload)
}

export function updateTitle(titleId: number, payload: Partial<TitlePayload>): Promise<TitleItem> {
  return http.put<TitleItem>(`/titles/${titleId}`, payload)
}

export function deleteTitle(titleId: number): Promise<void> {
  return http.delete<void>(`/titles/${titleId}`)
}

/** 副本清单接口返回 `{items}`（不是裸数组，也不带分页字段）。 */
export function listItems(titleId: number): Promise<{ items: ItemDetail[] }> {
  return http.get<{ items: ItemDetail[] }>(`/titles/${titleId}/items`)
}

export function addItem(titleId: number, payload: ItemPayload): Promise<ItemDetail> {
  return http.post<ItemDetail>(`/titles/${titleId}/items`, payload)
}

export function getItemByBarcode(barcode: string): Promise<ItemDetail> {
  return http.get<ItemDetail>(`/items/by-barcode/${encodeURIComponent(barcode)}`)
}

export function deleteItem(itemId: number): Promise<void> {
  return http.delete<void>(`/items/${itemId}`)
}
