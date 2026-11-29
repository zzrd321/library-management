<script setup lang="ts">
/**
 * 页头：标题 + 副标题 + 右侧操作区。
 * 全局样式 .page-header / .page-title / .page-subtitle 在 styles/index.css，页面直接复用。
 */
defineProps<{
  title: string
  subtitle?: string
}>()
</script>

<template>
  <div class="page-header">
    <div class="page-header__main">
      <h1 class="page-title">{{ title }}</h1>
      <p v-if="subtitle" class="page-subtitle">{{ subtitle }}</p>
      <slot name="extra" />
    </div>
    <div class="page-header__actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<style scoped>
.page-header__main {
  min-width: 0;
}

.page-header__actions {
  display: flex;
  flex-shrink: 0;
  gap: 8px;
  align-items: center;
}
</style>
