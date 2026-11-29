import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

/**
 * 路由表骨架（T29）。
 * 业务页面由 D 在 T33–T38 按 /readers、/cards、/titles 等路径逐页挂入；
 * 这里先把登录、越权、兜底三条基础路由立住，保证守卫链路可验证。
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

router.beforeEach((to) => {
  const auth = useAuthStore()

  if (to.meta.public) return true

  if (!auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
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
