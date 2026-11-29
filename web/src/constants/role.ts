/** 角色：前端内部统一用小写三值；后端 JWT/`/auth/me` 返回大写枚举。 */
export type Role = 'reader' | 'librarian' | 'admin'

/** 与 B 的 src/domain/common/enums.py:Role 一致（T10 契约 §2）。 */
export type ApiRole = 'READER' | 'LIBRARIAN' | 'SYSTEM_ADMIN'

export const ROLE_LABEL: Record<Role, string> = {
  reader: '读者',
  librarian: '图书管理员',
  admin: '系统管理员',
}

/** 后端枚举 → 前端角色的唯一映射；契约若新增取值，只改这里。 */
const ROLE_BY_API: Record<string, Role> = {
  READER: 'reader',
  LIBRARIAN: 'librarian',
  SYSTEM_ADMIN: 'admin',
}

/** 兼容历史/测试通道的小写与别名写法，避免旧数据把管理员降级成读者。 */
const ROLE_ALIASES: Record<string, Role> = {
  reader: 'reader',
  user: 'reader',
  librarian: 'librarian',
  clerk: 'librarian',
  admin: 'admin',
  system_admin: 'admin',
  sys_admin: 'admin',
}

export function normalizeRole(raw: string | null | undefined): Role {
  const key = (raw ?? '').trim()
  if (!key) return 'reader'
  const mapped = ROLE_BY_API[key.toUpperCase()] ?? ROLE_ALIASES[key.toLowerCase()]
  if (!mapped) {
    // 不静默放行：未知角色按最小权限处理并留痕，方便发现契约漂移
    console.warn(`[auth] 未识别的角色值：${key}，已按 reader 处理`)
    return 'reader'
  }
  return mapped
}

export function roleLabelOf(role: Role | null | undefined): string {
  return role ? ROLE_LABEL[role] : '未登录'
}
