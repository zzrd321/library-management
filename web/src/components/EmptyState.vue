<script setup lang="ts">
/** 空态：列表/区块无数据时的统一表现（与 ProTable 内置空态保持一致口径）。 */
withDefaults(
  defineProps<{
    description?: string
    imageSize?: number
  }>(),
  { description: '暂无数据', imageSize: 80 },
)
</script>

<template>
  <el-empty :description="description" :image-size="imageSize">
    <slot />
  </el-empty>
</template>
