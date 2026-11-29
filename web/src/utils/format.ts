import dayjs from 'dayjs'

/**
 * 金额 / 日期格式化统一入口（T31 约定）。
 * 后端金额对外以「元」为单位（数据库存分），因此这里只做展示格式化，不做单位换算。
 * 页面禁止各写一套：统一 `import { formatMoney, formatDate } from '@/utils/format'`。
 */

export function formatMoney(value: number | string | null | undefined): string {
  if (value === null || value === undefined || value === '') return '—'
  const num = typeof value === 'string' ? Number(value) : value
  if (!Number.isFinite(num)) return '—'
  return num.toFixed(2)
}

/** 元 + 两位小数，带货币符号，用于罚款、金额合计。 */
export function formatYuan(value: number | string | null | undefined): string {
  const text = formatMoney(value)
  return text === '—' ? text : `¥${text}`
}

export function formatDate(value: string | Date | null | undefined): string {
  if (!value) return '—'
  const d = dayjs(value)
  return d.isValid() ? d.format('YYYY-MM-DD') : '—'
}

export function formatDateTime(value: string | Date | null | undefined): string {
  if (!value) return '—'
  const d = dayjs(value)
  return d.isValid() ? d.format('YYYY-MM-DD HH:mm') : '—'
}

/** 空值统一展示口径，列表里禁止出现 null/undefined 字样。 */
export function formatText(value: unknown, fallback = '—'): string {
  if (value === null || value === undefined || value === '') return fallback
  return String(value)
}
