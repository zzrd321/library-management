<script setup lang="ts">
import { computed } from 'vue'

import { OVERDUE_META, resolveStatus, type StatusDomain } from '@/constants/status'

/**
 * 状态标签：状态→中文/颜色的唯一出口。
 * 用法：<StatusTag domain="card_status" :value="row.card_status" />
 * 逾期场景传 `overdue`（后端返回的 is_overdue），命中时强制显示红色“逾期”。
 */
const props = withDefaults(
  defineProps<{
    domain: StatusDomain
    value?: string | null
    overdue?: boolean
    size?: 'small' | 'default' | 'large'
  }>(),
  { value: '', overdue: false, size: 'small' },
)

const meta = computed(() => (props.overdue ? OVERDUE_META : resolveStatus(props.domain, props.value)))
</script>

<template>
  <el-tag :type="meta.type" :size="size" effect="light" disable-transitions>{{ meta.label }}</el-tag>
</template>
