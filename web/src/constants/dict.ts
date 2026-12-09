import type { SelectOption } from '@/components/types'

/**
 * 业务字典（枚举 → 中文）：前端展示的唯一入口。
 *
 * 状态类枚举走 C 的 `StatusTag`（`constants/status.ts`），这里只放**非状态**字典，
 * 避免同一套映射出现两个来源。取值与 `src/domain/common/enums.py` 严格一致。
 */
export const READER_CATEGORY_LABEL: Record<string, string> = {
  JUNIOR_COLLEGE: '大专生',
  UNDERGRADUATE: '本科生',
  POSTGRADUATE: '硕士生',
  DOCTORAL: '博士生',
  TEACHER: '教师',
}

export const READER_CATEGORY_OPTIONS: SelectOption[] = Object.entries(READER_CATEGORY_LABEL).map(
  ([value, label]) => ({ label, value }),
)

export function readerCategoryLabel(value?: string | null): string {
  if (!value) return '—'
  return READER_CATEGORY_LABEL[value] ?? value
}

export const ITEM_TYPE_LABEL: Record<string, string> = {
  CHINESE_BOOK: '中文图书',
  FOREIGN_BOOK: '外文图书',
  CHINESE_MAGAZINE: '中文期刊',
  FOREIGN_MAGAZINE: '外文期刊',
  THESIS: '学位论文',
}

export const ITEM_TYPE_OPTIONS: SelectOption[] = Object.entries(ITEM_TYPE_LABEL).map(
  ([value, label]) => ({ label, value }),
)

export function itemTypeLabel(value?: string | null): string {
  if (!value) return '—'
  return ITEM_TYPE_LABEL[value] ?? value
}

/** 借阅证状态下拉（含「未办证」NONE —— 后端支持该筛选值）。 */
export const CARD_STATUS_OPTIONS: SelectOption[] = [
  { label: '正常', value: 'ACTIVE' },
  { label: '挂失', value: 'LOST' },
  { label: '冻结', value: 'FROZEN' },
  { label: '已注销', value: 'CANCELLED' },
]

export const CARD_STATUS_WITH_NONE_OPTIONS: SelectOption[] = [
  ...CARD_STATUS_OPTIONS,
  { label: '未办证', value: 'NONE' },
]
