<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { getHealth, type HealthResponse } from '@/api/modules/system'

// 模板插值里不能直接写 import.meta，需先在脚本里取出。
const mode = import.meta.env.MODE

const loading = ref(false)
const healthy = ref<boolean | null>(null)
const payload = ref<HealthResponse | null>(null)
const errorMessage = ref('')
const checkedAt = ref('')

const stack = [
  { label: '框架', value: 'Vue 3.5（Composition API + <script setup> + TypeScript）' },
  { label: '构建', value: 'Vite 8' },
  { label: 'UI', value: 'Element Plus 2.14（按需引入 + zh-cn locale）' },
  { label: '状态', value: 'Pinia 4（auth store 已就位）' },
  { label: '路由', value: 'Vue Router 5（history 模式 + 守卫骨架）' },
  { label: '请求', value: 'Axios 1（/api/v1 基址 + Bearer 注入 + 401/403 统一处理）' },
]

async function check(): Promise<void> {
  loading.value = true
  errorMessage.value = ''
  try {
    payload.value = await getHealth()
    healthy.value = payload.value.status === 'ok'
  } catch (error) {
    payload.value = null
    healthy.value = false
    errorMessage.value = error instanceof Error ? error.message : String(error)
  } finally {
    checkedAt.value = new Date().toLocaleString('zh-CN', { hour12: false })
    loading.value = false
  }
}

onMounted(check)
</script>

<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h1 class="page-title">前端环境自检</h1>
        <p class="page-subtitle">T29 验收页 · 组员 C（前端基础）· 代理 /api/v1 与 /health → 127.0.0.1:8000</p>
      </div>
      <el-tag type="info" effect="plain">vite / {{ mode }}</el-tag>
    </div>

    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="这是一个工程验收页，不是业务页面"
      description="业务页面（读者、借阅证、图书、借还工作台等）由 D 在 T33–T38 交付。本页只负责证明脚手架、路由、请求层与代理链路可用。"
    />

    <el-row :gutter="16" class="cards">
      <el-col :xs="24" :lg="12">
        <el-card shadow="never" header="技术栈">
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item v-for="item in stack" :key="item.label" :label="item.label">
              {{ item.value }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>代理链路检查</span>
              <el-button size="small" :loading="loading" @click="check">重新检测</el-button>
            </div>
          </template>

          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="接口基址">/api/v1（对齐 B 的 openapi.json）</el-descriptions-item>
            <el-descriptions-item label="开发代理">/api* 与 /health → http://127.0.0.1:8000（原样转发）</el-descriptions-item>
            <el-descriptions-item label="检测端点">GET /health</el-descriptions-item>
            <el-descriptions-item label="后端响应">
              <el-tag v-if="loading" type="info">检测中…</el-tag>
              <el-tag v-else-if="healthy === true" type="success">正常 · {{ payload?.status }}</el-tag>
              <el-tag v-else-if="healthy === false" type="danger">失败</el-tag>
              <el-tag v-else type="info">未检测</el-tag>
              <span v-if="checkedAt" class="checked-at">{{ checkedAt }}</span>
            </el-descriptions-item>
          </el-descriptions>

          <el-alert
            v-if="healthy === false"
            class="error-box"
            type="error"
            :closable="false"
            :title="errorMessage || '代理未连通'"
            description="请确认后端已在 8000 端口启动：先激活 .venv，再执行 python -m uvicorn src.main:app --port 8000"
          />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="next-card" header="工程进度（C）">
      <el-timeline>
        <el-timeline-item timestamp="T29 ✅" placement="top" type="success">
          脚手架 + 代理 + 路由骨架 + 请求层
        </el-timeline-item>
        <el-timeline-item timestamp="T31 ✅" placement="top" type="success">
          通用组件：ProTable / QueryForm / StatusTag / FormDrawer / ConfirmButton 等（见 /dev/components）
        </el-timeline-item>
        <el-timeline-item timestamp="T30 ✅" placement="top" type="success">
          登录、主布局、角色菜单、路由守卫（真实接口 /auth/login、/auth/me）
        </el-timeline-item>
        <el-timeline-item timestamp="T32 / T39" placement="top">
          仪表盘图表组件（等 B 的 T20）、构建托管（等 D 的 T38）
        </el-timeline-item>
      </el-timeline>
    </el-card>
  </div>
</template>

<style scoped>
.cards {
  margin-top: 16px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.checked-at {
  margin-left: 8px;
  color: var(--app-text-muted);
  font-size: 12px;
}

.error-box {
  margin-top: 12px;
}

.next-card {
  margin-top: 16px;
}
</style>
