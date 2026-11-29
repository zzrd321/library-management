import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** 无需登录即可访问 */
    public?: boolean
    /** 允许访问的角色；不写表示登录即可访问 */
    roles?: string[]
    /** 浏览器标题，afterEach 统一拼接 */
    title?: string
    /** 顶栏标题右侧的补充说明 */
    subtitle?: string
  }
}
