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
