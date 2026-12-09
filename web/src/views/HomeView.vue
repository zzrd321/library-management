<script setup lang="ts">
import { computed } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import { useAuthStore } from '@/stores/auth'
import { formatText } from '@/utils/format'

/**
 * 工作台：登录后的落地页。
 *
 * 只放「当前身份」与「按角色裁剪的快捷入口」，不放开发进度、任务编号或演示入口；
 * 业务页面的进度类文案不应出现在最终用户界面。
 */
const auth = useAuthStore()

const welcome = computed(() => {
  if (!auth.user) return '欢迎'
  return `${auth.roleLabel} · ${auth.displayName}，欢迎回来`
})

const roleHint = computed(() => {
  switch (auth.role) {
    case 'reader':
      return '检索馆藏、预约图书，并在个人中心查看借阅、罚款与借阅证。'
    case 'librarian':
      return '办理借还、维护读者与馆藏、处理预约与罚款。'
    case 'admin':
      return '全部权限：规则、借阅证、管理员、系统数据与统计。'
    default:
      return ''
  }
})

const tips = computed(() => {
  switch (auth.role) {
    case 'reader':
      return '预约仅在标题下无可借副本时开放（BR-008）；到书后保留 3 天。'
    case 'librarian':
      return '借还工作台按「证号 → 条码 → 借出/归还」三步操作；还书会自动结算罚款并处理预约分配。'
    case 'admin':
      return '规则修改仅对新借阅/新罚款生效；CSV 导入为整批事务，任一行失败则整批不落库。'
    default:
      return ''
  }
})

const quickLinks = computed(() => {
  switch (auth.role) {
    case 'reader':
      return [
        { label: '馆藏检索', path: '/catalog' },
        { label: '我的借阅', path: '/loans' },
        { label: '我的预约', path: '/reservations' },
        { label: '个人中心', path: '/me' },
      ]
    case 'librarian':
      return [
        { label: '借还工作台', path: '/circulation' },
        { label: '读者管理', path: '/readers' },
        { label: '图书编目', path: '/titles' },
        { label: '罚款管理', path: '/fines' },
      ]
    case 'admin':
      return [
        { label: '规则配置', path: '/policies' },
        { label: '借阅证管理', path: '/cards' },
        { label: '管理员管理', path: '/admins' },
        { label: '系统工具', path: '/system' },
      ]
    default:
      return []
  }
})
</script>

<template>
  <div class="page">
    <PageHeader :title="welcome" :subtitle="roleHint">
      <template #actions>
        <el-button type="primary" @click="$router.push('/dashboard')">打开仪表盘</el-button>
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
        <el-card shadow="never" header="快捷入口">
          <div class="quick">
            <el-button
              v-for="link in quickLinks"
              :key="link.path"
              type="primary"
              plain
              @click="$router.push(link.path)"
            >
              {{ link.label }}
            </el-button>
          </div>
          <el-alert class="tip" type="info" :closable="false" show-icon :title="tips" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.quick {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.tip {
  margin-top: 16px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
</style>
