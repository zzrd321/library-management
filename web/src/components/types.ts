import type { FormFieldType, QueryFieldType } from '@/types/ui'

export interface SelectOption {
  label: string
  value: string | number | boolean
}

/** ProTable 顶部的查询条件字段（由 ProTable 转交 QueryForm 渲染）。 */
export interface QueryField {
  prop: string
  label: string
  type: QueryFieldType
  placeholder?: string
  options?: SelectOption[]
  /** 控件宽度，默认 180 */
  width?: number | string
}

/** 表格列定义：只描述“是什么”，渲染细节交给 ProTable。 */
export interface ProTableColumn {
  prop: string
  label: string
  width?: number | string
  minWidth?: number | string
  align?: 'left' | 'center' | 'right'
  fixed?: boolean | 'left' | 'right'
  sortable?: boolean | 'custom'
  showOverflowTooltip?: boolean
  /** 单元格纯文本格式化（未使用具名插槽时生效） */
  formatter?: (row: Record<string, unknown>, value: unknown, index: number) => string
}

/** ProTable 传给 fetch 的查询参数：统一分页字段 + 业务筛选条件。 */
export interface ProTableQuery {
  page: number
  size: number
  [key: string]: unknown
}

/**
 * 列表数据源：只要求“当前页数据 + 总数”，因此 B 的 Page<T> 可直接传入。
 * 页面把 `http.get<Page<ReaderView>>('/readers')` 包一层即可，无需转换。
 */
export type ProTableFetcher = (
  params: ProTableQuery,
) => Promise<{ items: readonly unknown[]; total: number }>

/** FormDrawer 的表单字段。 */
export interface FormField {
  prop: string
  label: string
  type: FormFieldType
  placeholder?: string
  options?: SelectOption[]
  disabled?: boolean
  /** textarea 行数 */
  rows?: number
  /** 透传给底层 Element Plus 控件的额外 props */
  props?: Record<string, unknown>
}

export type RowRecord = Record<string, any>
