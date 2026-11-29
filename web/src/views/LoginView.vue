<script setup lang="ts">
// 占位页：真正的登录表单、token 落库、跳转与守卫联调在 T30 交付。
// 这里先保证 /login 路由可达、401 拦截器有落脚点，避免脚手架阶段出现死链。
</script>

<template>
  <div class="login-wrap">
    <el-card class="login-card" shadow="never">
      <template #header>
        <div class="login-header">
          <span class="login-title">图书管理系统</span>
          <el-tag size="small" type="warning" effect="plain">T30 待交付</el-tag>
        </div>
      </template>

      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="登录页尚未实现"
        description="T30 会接入 B 的 T11 认证接口（POST /auth/login）。接口未就绪前按协作规则先走 mock，不空等。"
      />

      <div class="login-actions">
        <router-link to="/">
          <el-button type="primary" plain>先看环境自检</el-button>
        </router-link>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.login-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #eef2f7 0%, #f7f9fc 100%);
}

.login-card {
  width: min(420px, 92vw);
}

.login-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.login-title {
  font-size: 16px;
  font-weight: 600;
}

.login-actions {
  margin-top: 16px;
  text-align: right;
}
</style>
