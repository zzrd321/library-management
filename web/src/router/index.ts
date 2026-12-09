import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

/**
 * 路由表（T30 完成后的形态）。
 *
 * - `/login`、`/env-check`、`/dev/components`、`/403` 为公开路由；
 * - 业务页面挂在 BasicLayout 下，由 D 在 T33–T38 依次注册，并在 `meta.roles` 声明可见角色；
 *   未注册的菜单项在 `config/menu.ts` 里标记 pending，不会点进 404。
 */
export const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/',
    component: () => import('@/layouts/BasicLayout.vue'),
    children: [
      { path: '', redirect: { name: 'home' } },
      {
        path: 'home',
        name: 'home',
        component: () => import('@/views/HomeView.vue'),
        meta: { title: '工作台' },
      },
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { title: '仪表盘' },
      },
      {
        path: 'dev/charts',
        name: 'dev-charts',
        component: () => import('@/views/DevChartsView.vue'),
        // 统计接口对读者返回 403，图表演示页只给馆员/管理员
        meta: { title: '图表演示', roles: ['librarian', 'admin'] },
      },
      {
        path: 'readers',
        name: 'readers',
        component: () => import('@/views/ReadersView.vue'),
        meta: { title: '读者管理', roles: ['librarian', 'admin'] },
      },
      {
        path: 'cards',
        name: 'cards',
        component: () => import('@/views/CardsView.vue'),
        meta: { title: '借阅证管理', roles: ['admin'] },
      },
      {
        path: 'circulation',
        name: 'circulation',
        component: () => import('@/views/CirculationView.vue'),
        meta: { title: '借还工作台', roles: ['librarian', 'admin'] },
      },
      {
        path: 'titles',
        name: 'titles',
        component: () => import('@/views/TitlesView.vue'),
        meta: { title: '图书编目', roles: ['librarian', 'admin'] },
      },
      {
        path: 'catalog',
        name: 'catalog',
        component: () => import('@/views/CatalogView.vue'),
        meta: { title: '馆藏检索' },
      },
      {
        path: 'loans',
        name: 'loans',
        component: () => import('@/views/LoansView.vue'),
        meta: { title: '借阅记录' },
      },
      {
        path: 'reservations',
        name: 'reservations',
        component: () => import('@/views/ReservationsView.vue'),
        meta: { title: '预约管理' },
      },
      {
        path: 'fines',
        name: 'fines',
        component: () => import('@/views/FinesView.vue'),
        meta: { title: '罚款管理', roles: ['librarian', 'admin'] },
      },
      {
        path: 'policies',
        name: 'policies',
        component: () => import('@/views/PoliciesView.vue'),
        meta: { title: '规则配置', roles: ['admin'] },
      },
      {
        path: 'admins',
        name: 'admins',
        component: () => import('@/views/AdminsView.vue'),
        meta: { title: '管理员管理', roles: ['admin'] },
      },
      {
        path: 'me',
        name: 'me',
        component: () => import('@/views/MeView.vue'),
        meta: { title: '个人中心', roles: ['reader'] },
      },
      {
        path: 'system',
        name: 'system',
        component: () => import('@/views/SystemView.vue'),
        meta: { title: '系统工具', roles: ['admin'] },
      },
    ],
  },
  {
    path: '/env-check',
    name: 'env-check',
    component: () => import('@/views/EnvCheckView.vue'),
    meta: { public: true, title: '环境自检' },
  },
  {
    path: '/dev/components',
    name: 'dev-components',
    component: () => import('@/views/DevComponentsView.vue'),
    meta: { public: true, title: '组件演示' },
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('@/views/ForbiddenView.vue'),
    meta: { public: true, title: '无权限' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { public: true, title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  if (to.meta.public) {
    // 已登录还去登录页：直接送回工作台，避免重复登录
    if (to.name === 'login' && auth.isLoggedIn) return { name: 'home' }
    return true
  }

  if (!auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 刷新后可能只有 token 没有身份（localStorage 被清），以 /auth/me 为准补齐
  if (!auth.user) {
    try {
      await auth.refreshMe()
    } catch {
      auth.logout()
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }

  const allowed = to.meta.roles
  if (allowed?.length && auth.role && !allowed.includes(auth.role)) {
    return { name: 'forbidden' }
  }

  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 图书管理系统` : '图书管理系统'
})

export default router
