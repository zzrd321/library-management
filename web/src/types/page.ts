/** 列表分页契约：与 B 的 src/api/schemas/common.py 完全一致（T10 冻结项）。 */
export interface Page<T> {
  items: T[]
  /** 满足条件的总条数，不是当前页条数 */
  total: number
  page: number
  size: number
}

/** 列表查询参数：page 从 1 开始，size 默认 20、上限 100（后端约束）。 */
export interface PageQuery {
  page: number
  size: number
}

export const DEFAULT_PAGE_SIZE = 20
export const PAGE_SIZES: number[] = [10, 20, 50, 100]

export function emptyPage<T>(size: number = DEFAULT_PAGE_SIZE): Page<T> {
  return { items: [], total: 0, page: 1, size }
}
