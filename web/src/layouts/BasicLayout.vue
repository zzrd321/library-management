<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'

import StatusTag from '@/components/StatusTag.vue'
import { menusFor } from '@/config/menu'
import { useAuthStore } from '@/stores/auth'

/**
 * 主布局：左侧按角色过滤的菜单，右侧顶栏（页面标题 + 身份 + 退出）。
 * 菜单里 pending=true 的项由 D 在 T33–T38 交付，这里显式禁用并标「待交付」。
 */
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const groups = computed(() => menusFor(auth.role))
const pageTitle = computed(() => (route.meta.title as string | undefined) ?? '工作台')

async function onCommand(command: string | number | object): Promise<void> {
  if (command !== 'logout') return
  try {
    await ElMessageBox.confirm('确认退出登录？', '提示', {
      type: 'warning',
      confirmButtonText: '退出',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  auth.logout()
  await router.replace({ name: 'login' })
}
</script>

<template>
  <el-container class="layout">
    <el-aside width="220px" class="layout__aside">
      <div class="layout__brand">图书管理系统</div>
      <el-menu :default-active="route.path" router class="layout__menu">
        <el-menu-item-group v-for="group in groups" :key="group.title" :title="group.title">
          <el-menu-item
            v-for="item in group.items"
            :key="item.path"
            :index="item.path"
            :disabled="item.pending"
          >
            <span class="layout__menu-label">{{ item.title }}</span>
            <el-tag v-if="item.pending" size="small" type="info" effect="plain">待交付</el-tag>
          </el-menu-item>
        </el-menu-item-group>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="layout__header">
        <div class="layout__title">
          {{ pageTitle }}
          <span v-if="route.meta.subtitle" class="layout__subtitle">
            {{ route.meta.subtitle }}
          </span>
        </div>

        <div class="layout__user">
          <StatusTag v-if="auth.isReader && auth.user?.cardNo" domain="card_status" :value="auth.user.cardStatus" />
          <el-tag size="small" type="info" effect="plain">{{ auth.roleLabel }}</el-tag>

          <el-dropdown trigger="click" @command="onCommand">
            <span class="layout__account">
              {{ auth.displayName || '未登录' }}
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  {{ auth.user?.account ?? '' }}
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="layout__main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout {
  height: 100vh;
}

.layout__aside {
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid var(--app-border);
}

.layout__brand {
  display: flex;
  align-items: center;
  height: 56px;
  padding: 0 16px;
  font-size: 16px;
  font-weight: 600;
  border-bottom: 1px solid var(--app-border);
}

.layout__menu {
  flex: 1;
  overflow-y: auto;
  border-right: none;
}

.layout__menu-label {
  flex: 1;
}

.layout__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  background: #fff;
  border-bottom: 1px solid var(--app-border);
}

.layout__title {
  font-size: 16px;
  font-weight: 600;
}

.layout__subtitle {
  margin-left: 8px;
  color: var(--app-text-muted);
  font-size: 12px;
  font-weight: 400;
}

.layout__user {
  display: flex;
  gap: 8px;
  align-items: center;
}

.layout__account {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  color: var(--app-text);
  cursor: pointer;
}

.layout__main {
  padding: 0;
  overflow-y: auto;
  background: var(--app-bg);
}
</style>
