import type { Role } from '@/constants/role'

/**
 * 侧边栏菜单：一处声明「路径 + 标题 + 可见角色 + 是否已交付」。
 *
 * `pending: true` 表示该页面由 D 在 T33–T38 交付，路由尚未注册 —— 菜单里显示为
 * 禁用项并带「待交付」标记，避免点进去 404，也让答辩时一眼看出进度。
 * D 交付页面后，只需把对应项的 pending 去掉，并在 router 里注册路由。
 */
export interface MenuItem {
  path: string
  title: string
  /** 不写 = 所有已登录角色可见 */
  roles?: Role[]
  pending?: boolean
}

export interface MenuGroup {
  title: string
  items: MenuItem[]
}

export const MENU_GROUPS: MenuGroup[] = [
  {
    title: '总览',
    items: [
      { path: '/home', title: '工作台' },
      { path: '/dashboard', title: '仪表盘', pending: true },
    ],
  },
  {
    title: '读者服务',
    items: [
      { path: '/readers', title: '读者管理', roles: ['librarian', 'admin'], pending: true },
      { path: '/cards', title: '借阅证管理', roles: ['admin'], pending: true },
    ],
  },
  {
    title: '馆藏',
    items: [
      { path: '/titles', title: '图书编目', roles: ['librarian', 'admin'], pending: true },
      { path: '/catalog', title: '馆藏检索', pending: true },
    ],
  },
  {
    title: '流通',
    items: [
      { path: '/circulation', title: '借还工作台', roles: ['librarian', 'admin'], pending: true },
      { path: '/loans', title: '借阅记录', pending: true },
      { path: '/reservations', title: '预约管理', pending: true },
      { path: '/fines', title: '罚款管理', roles: ['librarian', 'admin'], pending: true },
    ],
  },
  {
    title: '系统',
    items: [
      { path: '/policies', title: '规则配置', roles: ['admin'], pending: true },
      { path: '/admins', title: '管理员管理', roles: ['admin'], pending: true },
      { path: '/me', title: '个人中心', roles: ['reader'], pending: true },
      { path: '/system', title: '系统工具', roles: ['admin'], pending: true },
      { path: '/dev/components', title: '组件演示（C）' },
    ],
  },
]

/** 按角色过滤：未登录只看公开项；管理员看到全部。 */
export function menusFor(role: Role | null): MenuGroup[] {
  if (!role) return []
  return MENU_GROUPS.map((group) => ({
    title: group.title,
    items: group.items.filter((item) => !item.roles || item.roles.includes(role)),
  })).filter((group) => group.items.length > 0)
}
