import type { TagType } from '@/types/ui'

/**
 * 状态枚举 → 中文/颜色：唯一事实来源。
 *
 * 取值依据 D 的 docs/team/D-D1-页面原型与字段清单.md §1.4（C 已确认：橙=中间态，
 * 灰=终态；逾期由后端 is_overdue 派生，不参与枚举映射）。
 * 业务页面禁止在页面内写中文状态判断，一律 `<StatusTag domain="..." :value="..." />`。
 */
export type StatusDomain =
  | 'card_status'
  | 'item_status'
  | 'loan_status'
  | 'reservation_status'
  | 'fine_status'

export interface StatusMeta {
  label: string
  type: TagType
}

export const STATUS_MAP: Record<StatusDomain, Record<string, StatusMeta>> = {
  card_status: {
    ACTIVE: { label: '正常', type: 'success' },
    LOST: { label: '挂失', type: 'warning' },
    FROZEN: { label: '冻结', type: 'warning' },
    CANCELLED: { label: '已注销', type: 'info' },
  },
  item_status: {
    AVAILABLE: { label: '可借', type: 'success' },
    BORROWED: { label: '在借', type: 'primary' },
    RESERVED: { label: '预约保留', type: 'primary' },
    UNAVAILABLE: { label: '停用', type: 'info' },
  },
  loan_status: {
    ACTIVE: { label: '在借', type: 'primary' },
    RETURNED: { label: '已归还', type: 'info' },
  },
  reservation_status: {
    WAITING: { label: '排队中', type: 'primary' },
    READY: { label: '已到书', type: 'warning' },
    CANCELLED: { label: '已取消', type: 'info' },
    FULFILLED: { label: '已借出', type: 'success' },
  },
  fine_status: {
    UNPAID: { label: '未缴', type: 'danger' },
    PAID: { label: '已缴', type: 'success' },
  },
}

export const OVERDUE_META: StatusMeta = { label: '逾期', type: 'danger' }

/** 未知取值不要静默吞掉：原样展示并标灰，便于发现契约漂移。 */
export function resolveStatus(domain: StatusDomain, value?: string | null): StatusMeta {
  const key = (value ?? '').toUpperCase()
  return STATUS_MAP[domain]?.[key] ?? { label: value ?? '—', type: 'info' }
}
