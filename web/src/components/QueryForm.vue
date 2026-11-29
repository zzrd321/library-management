<script setup lang="ts">
import { ref, watch } from 'vue'

import type { QueryField, RowRecord } from '@/components/types'

/**
 * 查询表单：ProTable 内部使用，也可单独放在页面顶部。
 * 只负责收集条件，不负责请求；「查询 / 重置」通过事件交给父组件。
 */
const props = withDefaults(
  defineProps<{
    fields: QueryField[]
    query?: Record<string, unknown>
    loading?: boolean
    searchText?: string
    resetText?: string
  }>(),
  {
    query: () => ({}),
    loading: false,
    searchText: '查询',
    resetText: '重置',
  },
)

const emit = defineEmits<{
  (e: 'search', query: Record<string, unknown>): void
  (e: 'reset'): void
}>()

const local = ref<RowRecord>({ ...props.query })

watch(
  () => props.query,
  (next) => {
    local.value = { ...(next ?? {}) }
  },
  { deep: true },
)

function widthStyle(field: QueryField): Record<string, string> {
  const width = field.width ?? 180
  return { width: typeof width === 'number' ? `${width}px` : width }
}

function onSearch(): void {
  emit('search', { ...local.value })
}

function onReset(): void {
  local.value = {}
  emit('reset')
}
</script>

<template>
  <el-form class="query-form" :inline="true" @submit.prevent="onSearch">
    <el-form-item v-for="field in fields" :key="field.prop" :label="field.label">
      <el-input
        v-if="field.type === 'input'"
        v-model="local[field.prop]"
        :placeholder="field.placeholder ?? `请输入${field.label}`"
        :style="widthStyle(field)"
        clearable
        @keyup.enter="onSearch"
      />
      <el-select
        v-else-if="field.type === 'select'"
        v-model="local[field.prop]"
        :placeholder="field.placeholder ?? `请选择${field.label}`"
        :style="widthStyle(field)"
        clearable
      >
        <el-option
          v-for="option in field.options ?? []"
          :key="String(option.value)"
          :label="option.label"
          :value="option.value"
        />
      </el-select>
      <el-date-picker
        v-else-if="field.type === 'date'"
        v-model="local[field.prop]"
        type="date"
        :placeholder="field.placeholder ?? '选择日期'"
        value-format="YYYY-MM-DD"
        :style="widthStyle(field)"
      />
      <el-date-picker
        v-else-if="field.type === 'daterange'"
        v-model="local[field.prop]"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="YYYY-MM-DD"
        :style="widthStyle({ ...field, width: field.width ?? 260 })"
      />
      <el-input-number
        v-else-if="field.type === 'number'"
        v-model="local[field.prop]"
        :style="widthStyle(field)"
        controls-position="right"
      />
    </el-form-item>

    <el-form-item>
      <el-button type="primary" :loading="loading" @click="onSearch">{{ searchText }}</el-button>
      <el-button @click="onReset">{{ resetText }}</el-button>
    </el-form-item>
  </el-form>
</template>

<style scoped>
.query-form {
  display: flex;
  flex-wrap: wrap;
  row-gap: 4px;
}

.query-form :deep(.el-form-item) {
  margin-right: 12px;
  margin-bottom: 12px;
}
</style>
