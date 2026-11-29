import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from '@/App.vue'
import router from '@/router'
import { setUnauthorizedHandler } from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import '@/styles/index.css'

// 装配顺序：Pinia 必须先于 Router，因为路由守卫会读取 auth store。
const app = createApp(App)
app.use(createPinia())
app.use(router)

// 401 的统一出口：清会话 + 回登录页并记住原地址（避免请求层反向依赖 router）
setUnauthorizedHandler(async () => {
  const auth = useAuthStore()
  auth.logout()
  const current = router.currentRoute.value
  if (current.name !== 'login') {
    await router.replace({ name: 'login', query: { redirect: current.fullPath } })
  }
})

app.mount('#app')
