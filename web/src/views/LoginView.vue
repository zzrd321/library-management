<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'

import { useAuthStore } from '@/stores/auth'

/**
 * 登录页（T30）：接 B 的 T11 `POST /api/v1/auth/login`。
 * 失败统一 401（后端不区分“账号不存在/口令错误”），由 http 拦截器弹提示，
 * 这里只把同一句提示留在表单上方，方便反复试。
 */
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const formRef = ref<FormInstance>()
const form = reactive({ account: '', password: '' })
const errorMessage = ref('')

const rules: FormRules = {
  account: [{ required: true, message: '请输入证号或工号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

function safeRedirect(): string {
  const target = route.query.redirect
  // 只接受站内绝对路径，避免被构造成外站跳转
  return typeof target === 'string' && target.startsWith('/') && !target.startsWith('//')
    ? target
    : '/home'
}

async function submit(): Promise<void> {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  errorMessage.value = ''
  try {
    await auth.login(form.account, form.password)
    await router.replace(safeRedirect())
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '登录失败，请稍后重试'
  }
}
</script>

<template>
  <div class="login">
    <el-card class="login__card" shadow="never">
      <div class="login__header">
        <h1 class="login__title">图书管理系统</h1>
        <p class="login__subtitle">证号 / 工号 + 密码登录</p>
      </div>

      <el-alert
        v-if="errorMessage"
        class="login__error"
        type="error"
        :closable="false"
        show-icon
        :title="errorMessage"
      />

      <el-form ref="formRef" :model="form" :rules="rules" size="large" @submit.prevent="submit">
        <el-form-item prop="account">
          <el-input
            v-model="form.account"
            placeholder="证号 / 工号（如 2024001、lib01、admin）"
            autocomplete="username"
            clearable
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="密码"
            autocomplete="current-password"
            show-password
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            class="login__submit"
            type="primary"
            size="large"
            :loading="auth.submitting"
            @click="submit"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>

      <el-collapse class="login__demo">
        <el-collapse-item title="开发/演示账号（答辩环境请忽略）" name="demo">
          <div class="login__demo-list">
            <span>系统管理员 <code>admin / admin123</code></span>
            <span>图书管理员 <code>lib01 / lib123</code></span>
            <span>读者 <code>2024001 / 123456</code></span>
          </div>
        </el-collapse-item>
      </el-collapse>
    </el-card>
  </div>
</template>

<style scoped>
.login {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 24px;
  background: linear-gradient(135deg, #eef2f7 0%, #f7f9fc 100%);
}

.login__card {
  width: min(420px, 100%);
}

.login__header {
  margin-bottom: 16px;
  text-align: center;
}

.login__title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.login__subtitle {
  margin: 6px 0 0;
  color: var(--app-text-muted);
  font-size: 13px;
}

.login__error {
  margin-bottom: 12px;
}

.login__submit {
  width: 100%;
}

.login__demo {
  margin-top: 8px;
  border-top: none;
}

.login__demo-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  color: var(--app-text-secondary);
  font-size: 12px;
}

.login__demo-list code {
  padding: 1px 4px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
}
</style>
