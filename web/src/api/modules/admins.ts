import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 管理员账号接口（B 的 T19，契约 `docs/api/T10-接口契约-v1.md` §5.8）。
 *
 * 当前仅支持新建 LIBRARIAN（系统管理员账号不允许通过接口创建）；
 * 删除为逻辑删除，历史借阅的经办人记录保留。
 */
export interface AdminItem {
  admin_id: number
  staff_no: string
  name: string
  role: string
  created_at: string | null
  deleted: number
}

export interface AdminQuery {
  page: number
  size: number
  keyword?: string
}

export interface AdminPayload {
  staff_no: string
  name: string
  password: string
  role?: string
}

export function listAdmins(params: AdminQuery): Promise<Page<AdminItem>> {
  return http.get<Page<AdminItem>>('/admins', { params })
}

export function createAdmin(payload: AdminPayload): Promise<AdminItem> {
  return http.post<AdminItem>('/admins', payload)
}

export function deleteAdmin(adminId: number): Promise<void> {
  return http.delete<void>(`/admins/${adminId}`)
}
