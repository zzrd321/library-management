/**
 * 会话存储的唯一读写入口。
 *
 * 单独抽出来是为了避免循环依赖：api/client 需要读 token、auth store 需要写 token，
 * 两者都只依赖本模块，不互相引用。
 */
export const TOKEN_KEY = 'lib.token'
export const USER_KEY = 'lib.user'

export function readToken(): string {
  try {
    return localStorage.getItem(TOKEN_KEY) ?? ''
  } catch {
    return ''
  }
}

export function writeToken(token: string): void {
  try {
    localStorage.setItem(TOKEN_KEY, token)
  } catch {
    /* 隐私模式等场景写入失败时降级为内存态，不阻断登录流程 */
  }
}

export function clearSession(): void {
  try {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  } catch {
    /* ignore */
  }
}
