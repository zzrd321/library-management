import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { clearSession, readToken, USER_KEY, writeToken } from '@/api/session'

/**
 * 角色取值以后端 JWT / /auth/me 返回为准。
 * B 的 T11 尚未冻结，这里先做大小写与常见别名归一化；
 * 接口定稿后只需要改 ROLE_ALIASES，业务页面统一引用这里，禁止页面内手写角色字符串。
 */
export type Role = 'reader' | 'librarian' | 'admin'

const ROLE_ALIASES: Record<string, Role> = {
  reader: 'reader',
  user: 'reader',
  librarian: 'librarian',
  clerk: 'librarian',
  admin: 'admin',
  sys_admin: 'admin',
  system_admin: 'admin',
}

/** POST /auth/login 返回体（B 的 T11 契约占位）。 */
export interface LoginResult {
  token: string
  role: string
  id: number | string
  name: string
}

export interface AuthUser {
  id: number | string
  name: string
  role: Role
}

function normalizeRole(raw: string): Role {
  const key = raw.trim().toLowerCase()
  const mapped = ROLE_ALIASES[key]
  if (!mapped) {
    // 契约未覆盖的取值不要静默当成读者放行，先告警再按最小权限处理。
    console.warn(`[auth] 未识别的角色值：${raw}，已按 reader 处理`)
    return 'reader'
  }
  return mapped
}

function readUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(USER_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as AuthUser
    if (!parsed || typeof parsed !== 'object' || !parsed.role) return null
    return parsed
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(readToken())
  const user = ref<AuthUser | null>(readUser())

  const isLoggedIn = computed(() => token.value !== '')
  const role = computed<Role | null>(() => user.value?.role ?? null)
  const displayName = computed(() => user.value?.name ?? '')

  function setSession(result: LoginResult): void {
    const nextUser: AuthUser = {
      id: result.id,
      name: result.name,
      role: normalizeRole(result.role),
    }
    token.value = result.token
    user.value = nextUser
    writeToken(result.token)
    try {
      localStorage.setItem(USER_KEY, JSON.stringify(nextUser))
    } catch {
      /* 写入失败时仅保留内存态，刷新后重新登录 */
    }
  }

  function logout(): void {
    token.value = ''
    user.value = null
    clearSession()
  }

  return { token, user, isLoggedIn, role, displayName, setSession, logout }
})
