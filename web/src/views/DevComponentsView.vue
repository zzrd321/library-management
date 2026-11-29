<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

import type { FormField, ProTableFetcher, QueryField, RowRecord } from '@/components/types'
import { formatDate, formatYuan } from '@/utils/format'
import { STATUS_MAP, type StatusDomain } from '@/constants/status'

/**
 * T31 组件 Demo 页：给 D 直接照抄的最小可用示例。
 * 数据是本地 mock，只演示组件契约；真实页面把 fetcher 换成 http.get('/xxx', { params }) 即可。
 */

const columns = [
  { prop: 'reader_no', label: '学号/工号', width: 130, fixed: 'left' as const },
  { prop: 'name', label: '姓名', width: 100 },
  { prop: 'category', label: '类型', width: 100 },
  { prop: 'card_status', label: '借阅证', width: 100 },
  { prop: 'borrow_count', label: '在借', width: 80, align: 'center' as const },
  { prop: 'fine_amount', label: '欠费', width: 100, align: 'right' as const },
  { prop: 'created_at', label: '办证日期', width: 120 },
]

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '学号 / 姓名' },
  {
    prop: 'card_status',
    label: '借阅证状态',
    type: 'select',
    options: [
      { label: '正常', value: 'ACTIVE' },
      { label: '挂失', value: 'LOST' },
      { label: '冻结', value: 'FROZEN' },
      { label: '已注销', value: 'CANCELLED' },
    ],
  },
]

const formFields: FormField[] = [
  { prop: 'reader_no', label: '学号/工号', type: 'input' },
  { prop: 'name', label: '姓名', type: 'input' },
  {
    prop: 'category',
    label: '读者类型',
    type: 'select',
    options: [
      { label: '大专生', value: 'JUNIOR_COLLEGE' },
      { label: '本科生', value: 'UNDERGRADUATE' },
      { label: '硕士生', value: 'POSTGRADUATE' },
      { label: '博士生', value: 'DOCTORAL' },
      { label: '教师', value: 'TEACHER' },
    ],
  },
  { prop: 'remark', label: '备注', type: 'textarea', rows: 3 },
]

const formRules = {
  reader_no: [{ required: true, message: '请输入学号/工号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
}

const CATEGORY_LABEL: Record<string, string> = {
  JUNIOR_COLLEGE: '大专生',
  UNDERGRADUATE: '本科生',
  POSTGRADUATE: '硕士生',
  DOCTORAL: '博士生',
  TEACHER: '教师',
}

const baseRows: RowRecord[] = Array.from({ length: 37 }, (_, index) => {
  const statuses = ['ACTIVE', 'LOST', 'FROZEN', 'CANCELLED']
  const categories = ['UNDERGRADUATE', 'POSTGRADUATE', 'DOCTORAL', 'TEACHER']
  return {
    id: index + 1,
    reader_no: `2024${String(index + 1).padStart(3, '0')}`,
    name: `读者${index + 1}`,
    category: categories[index % categories.length],
    card_status: statuses[index % statuses.length],
    borrow_count: index % 5,
    fine_amount: index % 4 === 0 ? 12.5 : 0,
    created_at: `2024-09-${String((index % 28) + 1).padStart(2, '0')}`,
  }
})

const fetcher: ProTableFetcher = async (params) => {
  await new Promise((resolve) => setTimeout(resolve, 350))
  const keyword = String(params.keyword ?? '').trim()
  const status = String(params.card_status ?? '').trim()
  const filtered = baseRows.filter((row) => {
    const matchKeyword =
      !keyword || String(row.reader_no).includes(keyword) || String(row.name).includes(keyword)
    const matchStatus = !status || row.card_status === status
    return matchKeyword && matchStatus
  })
  const start = (params.page - 1) * params.size
  return { items: filtered.slice(start, start + params.size), total: filtered.length }
}

const tableRef = ref<{ reload: () => Promise<void> } | null>(null)

const drawerOpen = ref(false)
const drawerTitle = ref('新增读者')
const drawerModel = ref<RowRecord>({})
const submitting = ref(false)

function openCreate(): void {
  drawerTitle.value = '新增读者'
  drawerModel.value = { reader_no: '', name: '', category: 'UNDERGRADUATE', remark: '' }
  drawerOpen.value = true
}

function openEdit(row: RowRecord): void {
  drawerTitle.value = `编辑读者 ${row.name}`
  drawerModel.value = { ...row }
  drawerOpen.value = true
}

async function submitForm(payload: RowRecord): Promise<void> {
  submitting.value = true
  try {
    await new Promise((resolve) => setTimeout(resolve, 500))
    ElMessage.success(`已保存（演示，未落库）：${payload.reader_no ?? ''}`)
    drawerOpen.value = false
    await tableRef.value?.reload()
  } finally {
    submitting.value = false
  }
}

async function cancelCard(row: RowRecord): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 400))
  ElMessage.success(`已注销借阅证（演示）：${row.reader_no}`)
}

const domains: { domain: StatusDomain; label: string }[] = [
  { domain: 'card_status', label: '借阅证' },
  { domain: 'item_status', label: '副本' },
  { domain: 'loan_status', label: '借阅' },
  { domain: 'reservation_status', label: '预约' },
  { domain: 'fine_status', label: '罚款' },
]
</script>

<template>
  <div class="page">
    <PageHeader title="通用组件演示（T31）" subtitle="D 直接照抄本页即可：ProTable / StatusTag / FormDrawer / ConfirmButton / PageHeader / EmptyState">
      <template #actions>
        <el-button @click="tableRef?.reload()">重新加载</el-button>
        <el-button type="primary" @click="openCreate">新增读者</el-button>
      </template>
    </PageHeader>

    <el-card shadow="never" class="block">
      <template #header><span>1. 状态标签 StatusTag（唯一映射来源：constants/status.ts）</span></template>
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item v-for="item in domains" :key="item.domain" :label="item.label">
          <el-space wrap>
            <StatusTag
              v-for="key in Object.keys(STATUS_MAP[item.domain])"
              :key="key"
              :domain="item.domain"
              :value="key"
            />
          </el-space>
        </el-descriptions-item>
        <el-descriptions-item label="逾期（派生）">
          <StatusTag domain="loan_status" value="ACTIVE" overdue />
          <span class="hint">后端返回 is_overdue=true 时传 overdue</span>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header><span>2. 分页表格 ProTable + 查询表单 + 二次确认 + 表单抽屉</span></template>

      <ProTable
        ref="tableRef"
        :columns="columns"
        :fetch="fetcher"
        :query-schema="querySchema"
        row-key="id"
      >
        <template #category="{ row }">{{ CATEGORY_LABEL[String(row.category)] ?? row.category }}</template>
        <template #card_status="{ row }">
          <StatusTag domain="card_status" :value="row.card_status" />
        </template>
        <template #fine_amount="{ row }">
          <span :class="{ 'text-danger': Number(row.fine_amount) > 0 }">{{ formatYuan(row.fine_amount) }}</span>
        </template>
        <template #created_at="{ row }">{{ formatDate(row.created_at) }}</template>

        <template #actions="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <ConfirmButton
            :title="`确认注销借阅证 ${row.reader_no}？`"
            text="注销"
            type="warning"
            :on-confirm="() => cancelCard(row)"
            success-message=""
          />
        </template>
      </ProTable>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header><span>3. 空态 EmptyState</span></template>
      <EmptyState description="这里演示空态组件；ProTable 无数据时自动使用同一套空态">
        <el-button type="primary" plain @click="openCreate">新增一条</el-button>
      </EmptyState>
    </el-card>

    <FormDrawer
      v-model="drawerOpen"
      :title="drawerTitle"
      :fields="formFields"
      :model="drawerModel"
      :rules="formRules"
      :submitting="submitting"
      @submit="submitForm"
    />
  </div>
</template>

<style scoped>
.block {
  margin-bottom: 16px;
}

.hint {
  margin-left: 8px;
  color: var(--app-text-muted);
  font-size: 12px;
}

.text-danger {
  color: var(--el-color-danger);
}
</style>
