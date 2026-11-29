import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from '@/App.vue'
import router from '@/router'
import '@/styles/index.css'

// 装配顺序：Pinia 必须先于 Router，因为路由守卫会读取 auth store。
const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
