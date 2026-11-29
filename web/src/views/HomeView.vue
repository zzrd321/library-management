<script setup lang="ts">
import { computed } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import { useAuthStore } from '@/stores/auth'
import { formatText } from '@/utils/format'

/**
 * 工作台占位页（T30 提供落地页）。
 * 业务首页由 D 的仪表盘（T32）替换；这里先让登录后的跳转有明确归宿，
 * 并把「当前身份到底是谁」显示出来，便于联调时肉眼核对 token 解析是否正确。
 */
const auth = useAuthStore()

const welcome = computed(() => {
  if (!auth.user) return '欢迎'
  return `${auth.roleLabel} · ${auth.displayName}，欢迎回来`
})

const roleHint = computed(() => {
  switch (auth.role) {
    case 'reader':
      return '你可以检索馆藏、查看自己的借阅/预约/罚款与借阅证状态（页面由 D 在 T36–T37 交付）。'
    case 'librarian':
      return '你可以办理借还、维护读者与馆藏（页面由 D 在 T33–T35 交付）。'
    case 'admin':
      return '你拥有全部权限：规则配置、管理员管理、系统工具（页面由 D 在 T37–T38 交付）。'
    default:
      return ''
  }
})
</script>

<template>
  <div class="page">
    <PageHeader :title="welcome" :subtitle="roleHint">
      <template #actions>
        <el-button @click="$router.push('/dev/components')">组件演示</el-button>
      </template>
    </PageHeader>

    <el-row :gutter="16">
      <el-col :xs="24" :lg="12">
        <el-card shadow="never" header="当前身份">
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="姓名">{{ formatText(auth.user?.name) }}</el-descriptions-item>
            <el-descriptions-item label="账号">{{ formatText(auth.user?.account) }}</el-descriptions-item>
            <el-descriptions-item label="角色">
              <el-tag size="small" type="info" effect="plain">{{ auth.roleLabel }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item v-if="auth.user?.staffNo" label="工号">
              {{ auth.user.staffNo }}
            </el-descriptions-item>
            <el-descriptions-item v-if="auth.isReader" label="借阅证">
              <span class="mono">{{ formatText(auth.user?.cardNo, '未办证') }}</span>
            </el-descriptions-item>
            <el-descriptions-item v-if="auth.isReader" label="借阅证状态">
              <StatusTag v-if="auth.user?.cardNo" domain="card_status" :value="auth.user.cardStatus" />
              <span v-else>—</span>
            </el-descriptions-item>
            <el-descriptions-item v-if="auth.isReader" label="读者类型">
              {{ formatText(auth.user?.readerCategory) }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card shadow="never" header="进度说明">
          <el-timeline>
            <el-timeline-item timestamp="C · T29/T31 已完成" type="success" placement="top">
              脚手架与通用组件（ProTable / StatusTag / FormDrawer / ConfirmButton 等）可直接复用
            </el-timeline-item>
            <el-timeline-item timestamp="B · 接口推进中" placement="top">
              认证已可用；读者/借阅证/图书/流通接口按 T13–T21 陆续交付
            </el-timeline-item>
            <el-timeline-item timestamp="D · T33–T38 待开工" placement="top">
              业务页面交付后，左侧菜单中「待交付」标记会自动消失（由 C 摘除 pending）
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
</style>
