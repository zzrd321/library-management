<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

import type { ButtonType } from '@/types/ui'

/**
 * 二次确认按钮：删除、注销、缴纳、释放预约等不可逆/高风险操作的统一入口。
 * 用法：<ConfirmButton title="确认注销借阅证 C2026000001？" type="danger" :on-confirm="doCancel" />
 * 约定：title 必须含对象标识；执行中按钮 loading 且禁用，天然防重复提交。
 */
const props = withDefaults(
  defineProps<{
    title: string
    type?: ButtonType
    /** 按钮文字；使用默认插槽时可省略 */
    text?: string
    confirmText?: string
    cancelText?: string
    disabled?: boolean
    loading?: boolean
    successMessage?: string
    width?: number
    onConfirm?: () => Promise<void> | void
  }>(),
  {
    type: 'danger',
    text: '删除',
    confirmText: '确定',
    cancelText: '取消',
    disabled: false,
    loading: false,
    successMessage: '操作成功',
    width: 280,
    onConfirm: undefined,
  },
)

const busy = ref(false)

async function run(): Promise<void> {
  if (!props.onConfirm) return
  busy.value = true
  try {
    await props.onConfirm()
    if (props.successMessage) ElMessage.success(props.successMessage)
  } catch {
    // 失败提示已由 http 拦截器统一弹出，这里只负责恢复按钮状态
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <el-popconfirm
    :title="title"
    :confirm-button-text="confirmText"
    :cancel-button-text="cancelText"
    :width="width"
    @confirm="run"
  >
    <template #reference>
      <el-button :type="type" :size="'small'" :disabled="disabled" :loading="busy || loading" link>
        <slot>{{ text }}</slot>
      </el-button>
    </template>
  </el-popconfirm>
</template>
