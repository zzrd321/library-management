import { http } from '@/api/client'
import type { ApiRole } from '@/constants/role'

/**
 * 认证接口（B 的 T11，契约见 docs/api/T10-接口契约-v1.md §2）。
 * - POST /auth/login  → 200 {token, role, id, name}；失败统一 401
 * - GET  /auth/me     → 当前身份（读者额外带 reader_no / card_no / card_status）
 * - POST /auth/logout → 204（无服务端会话）
 */
export interface LoginPayload {
  account: string
  password: string
}

export interface LoginResult {
  token: string
  role: ApiRole
  id: number
  name: string
}

export interface MeResult {
  id: number
  role: ApiRole
  name: string
  account: string
  staff_no?: string | null
  reader_id?: number | null
  reader_no?: string | null
  reader_category?: string | null
  card_no?: string | null
  card_status?: string | null
  extra?: Record<string, unknown>
}

export function login(payload: LoginPayload): Promise<LoginResult> {
  return http.post<LoginResult>('/auth/login', payload)
}

export function fetchMe(): Promise<MeResult> {
  return http.get<MeResult>('/auth/me')
}

/** 退出：后端无会话，仅用于契约完整性；前端以清本地 token 为准。 */
export function logout(): Promise<void> {
  return http.post<void>('/auth/logout')
}
