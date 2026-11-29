import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { fetchMe as apiFetchMe, login as apiLogin, type MeResult } from '@/api/modules/auth'
import { clearSession, readToken, USER_KEY, writeToken } from '@/api/session'
import { normalizeRole, roleLabelOf, type Role } from '@/constants/role'

/**
 * 登录态：token + 当前身份。契约以 B 的 T11 为准。
 *
 * 约定：
 * - token 落 localStorage（刷新不掉登录），user 一并缓存，首屏不用等接口就能渲染菜单；
 * - 刷新/重新打开页面时由路由守卫调用 `refreshMe()` 以库为准校正身份；
 * - (role, id) 才是完整身份——三种角色的 id 各自独立编号，不能只看 id。
 */
export interface AuthUser {
  id: number
  role: Role
  name: string
  account: string
  staffNo: string | null
  readerId: number | null
  readerNo: string | null
  readerCategory: string | null
  cardNo: string | null
  cardStatus: string | null
}

function mapMe(me: MeResult): AuthUser {
  return {
    id: me.id,
    role: normalizeRole(me.role),
    name: me.name,
    account: me.account,
    staffNo: me.staff_no ?? null,
    readerId: me.reader_id ?? null,
    readerNo: me.reader_no ?? null,
    readerCategory: me.reader_category ?? null,
    cardNo: me.card_no ?? null,
    cardStatus: me.card_status ?? null,
  }
}

function readStoredUser(): AuthUser | null {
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

function persistUser(user: AuthUser | null): void {
  try {
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user))
    else localStorage.removeItem(USER_KEY)
  } catch {
    /* 写入失败仅保留内存态 */
  }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref(readToken())
  const user = ref<AuthUser | null>(readStoredUser())
  const submitting = ref(false)

  const isLoggedIn = computed(() => token.value !== '')
  const role = computed<Role | null>(() => user.value?.role ?? null)
  const displayName = computed(() => user.value?.name ?? '')
  const roleLabel = computed(() => roleLabelOf(role.value))
  const isReader = computed(() => role.value === 'reader')
  const isAdmin = computed(() => role.value === 'admin')

  async function refreshMe(): Promise<void> {
    if (!token.value) return
    const me = await apiFetchMe()
    user.value = mapMe(me)
    persistUser(user.value)
  }

  async function login(account: string, password: string): Promise<void> {
    submitting.value = true
    try {
      const result = await apiLogin({ account: account.trim(), password })
      token.value = result.token
      writeToken(result.token)
      // 先用登录返回的最小信息立即可用，再取 /auth/me 补全借阅证等字段
      user.value = {
        id: result.id,
        role: normalizeRole(result.role),
        name: result.name,
        account: account.trim(),
        staffNo: null,
        readerId: null,
        readerNo: null,
        readerCategory: null,
        cardNo: null,
        cardStatus: null,
      }
      persistUser(user.value)
      await refreshMe()
    } finally {
      submitting.value = false
    }
  }

  /**
   * 退出：后端无服务端会话（POST /auth/logout 仅 204），因此只清本地。
   * 不调用接口是有意的——token 过期时调用会触发 401 拦截器跳转，反而干扰退出流程。
   */
  function logout(): void {
    token.value = ''
    user.value = null
    persistUser(null)
    clearSession()
  }

  return {
    token,
    user,
    submitting,
    isLoggedIn,
    role,
    displayName,
    roleLabel,
    isReader,
    isAdmin,
    login,
    logout,
    refreshMe,
  }
})
