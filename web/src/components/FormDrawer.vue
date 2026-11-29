<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'

import type { FormField, RowRecord } from '@/components/types'

/**
 * 表单抽屉：新增/编辑复用，内部持有一份表单副本，提交时才回传给页面。
 * 校验失败不关闭、不提交；提交中由父组件传 `submitting` 禁用按钮，防重复提交。
 */
const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title?: string
    fields: FormField[]
    model?: RowRecord
    rules?: FormRules
    submitting?: boolean
    width?: string
    labelWidth?: string
    submitText?: string
    cancelText?: string
  }>(),
  {
    title: '编辑',
    model: () => ({}) as RowRecord,
    rules: undefined,
    submitting: false,
    width: '480px',
    labelWidth: '96px',
    submitText: '保存',
    cancelText: '取消',
  },
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'submit', payload: RowRecord): void
  (e: 'closed'): void
}>()

const formRef = ref<FormInstance>()
const formData = ref<RowRecord>({})

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    formData.value = { ...props.model }
    void nextTick(() => formRef.value?.clearValidate())
  },
  { immediate: true },
)

function close(): void {
  emit('update:modelValue', false)
}

async function handleSubmit(): Promise<void> {
  if (!formRef.value) return
  try {
    const valid = await formRef.value.validate()
    if (!valid) return
  } catch {
    return
  }
  emit('submit', { ...formData.value })
}
</script>

<template>
  <el-drawer
    :model-value="modelValue"
    :title="title"
    :size="width"
    :close-on-click-modal="false"
    @update:model-value="(value: boolean) => !value && close()"
    @closed="emit('closed')"
  >
    <el-form ref="formRef" :model="formData" :rules="rules" :label-width="labelWidth">
      <el-form-item v-for="field in fields" :key="field.prop" :label="field.label" :prop="field.prop">
        <el-input
          v-if="field.type === 'input'"
          v-model="formData[field.prop]"
          :placeholder="field.placeholder ?? `请输入${field.label}`"
          :disabled="field.disabled"
          v-bind="field.props"
          clearable
        />
        <el-input
          v-else-if="field.type === 'textarea'"
          v-model="formData[field.prop]"
          type="textarea"
          :rows="field.rows ?? 3"
          :placeholder="field.placeholder ?? `请输入${field.label}`"
          :disabled="field.disabled"
          v-bind="field.props"
        />
        <el-input-number
          v-else-if="field.type === 'number'"
          v-model="formData[field.prop]"
          :disabled="field.disabled"
          controls-position="right"
          v-bind="field.props"
        />
        <el-select
          v-else-if="field.type === 'select'"
          v-model="formData[field.prop]"
          :placeholder="field.placeholder ?? `请选择${field.label}`"
          :disabled="field.disabled"
          v-bind="field.props"
          clearable
        >
          <el-option
            v-for="option in field.options ?? []"
            :key="String(option.value)"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
        <el-switch
          v-else-if="field.type === 'switch'"
          v-model="formData[field.prop]"
          :disabled="field.disabled"
          v-bind="field.props"
        />
        <el-date-picker
          v-else-if="field.type === 'date'"
          v-model="formData[field.prop]"
          type="date"
          value-format="YYYY-MM-DD"
          :placeholder="field.placeholder ?? '选择日期'"
          :disabled="field.disabled"
          v-bind="field.props"
        />
        <el-date-picker
          v-else-if="field.type === 'datetime'"
          v-model="formData[field.prop]"
          type="datetime"
          value-format="YYYY-MM-DD HH:mm:ss"
          :placeholder="field.placeholder ?? '选择时间'"
          :disabled="field.disabled"
          v-bind="field.props"
        />
      </el-form-item>

      <slot />
    </el-form>

    <template #footer>
      <div class="form-drawer__footer">
        <el-button @click="close">{{ cancelText }}</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">
          {{ submitText }}
        </el-button>
      </div>
    </template>
  </el-drawer>
</template>

<style scoped>
.form-drawer__footer {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}
</style>
