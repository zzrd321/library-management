<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'

import ConfirmButton from '@/components/ConfirmButton.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProTable from '@/components/ProTable.vue'
import StatusTag from '@/components/StatusTag.vue'
import type { ProTableColumn, ProTableFetcher, QueryField, RowRecord } from '@/components/types'
import {
  listLoans,
  listMyLoans,
  returnBook,
  type LoanItem,
  type LoanQuery,
} from '@/api/modules/loans'
import { itemTypeLabel } from '@/constants/dict'
import { useAuthStore } from '@/stores/auth'
import { formatDate, formatMoney } from '@/utils/format'

/**
 * 借阅记录（T36）。
 *
 * 馆员/管理员看全馆，读者只看本人（后端按 token 强制范围）：
 * 读者用 `/loans/readers/me/loans`，因此这里按角色切换数据源与列。
 */
const auth = useAuthStore()

interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)

const fetcher: ProTableFetcher = (params) => {
  if (auth.isReader) {
    return listMyLoans(params.page, params.size)
  }
  const query: LoanQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
    status: (params.status as string) || undefined,
    overdue_only: params.overdue_only === 'true' ? true : undefined,
  }
  return listLoans(query)
}

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '读者 / 条码 / 书名', width: 220 },
  {
    prop: 'status',
    label: '状态',
    type: 'select',
    options: [
      { label: '在借', value: 'ACTIVE' },
      { label: '已归还', value: 'RETURNED' },
    ],
  },
  { prop: 'overdue_only', label: '逾期', type: 'select', options: [{ label: '仅看逾期', value: 'true' }] },
]

const columns = computed<ProTableColumn[]>(() => {
  const base: ProTableColumn[] = [
    { prop: 'loan_id', label: '借阅号', width: 90 },
    ...(auth.isReader
      ? []
      : [{ prop: 'reader_name', label: '读者', width: 110 } as ProTableColumn]),
    { prop: 'title', label: '图书', minWidth: 180 },
    { prop: 'borrowed_at', label: '借出', width: 100 },
    { prop: 'due_date', label: '应还', width: 150 },
    { prop: 'returned_at', label: '归还', width: 100 },
    { prop: 'status', label: '状态', width: 90 },
    { prop: 'fine_amount', label: '罚款', width: 120, align: 'right' },
  ]
  return base
})

function onLoaded(value: number): void {
  total.value = value
}

async function handleReturn(row: RowRecord): Promise<void> {
  const loan = row as unknown as LoanItem
  const result = await returnBook(loan.loan_id, loan.reader_id)
  ElMessage.success(
    result.overdue_days > 0
      ? `已归还，逾期 ${result.overdue_days} 天，罚款 ¥${formatMoney(result.fine_amount)}`
      : '已归还',
  )
  await tableRef.value?.refresh()
}
</script>

<template>
  <div class="page">
    <PageHeader
      :title="auth.isReader ? '我的借阅' : '借阅记录'"
      :subtitle="`共 ${total} 条 · ${auth.isReader ? '仅显示本人记录' : '可按读者/条码/书名检索，支持只看逾期'}`"
    />

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="loan_id"
      empty-text="没有符合条件的借阅记录"
      @loaded="onLoaded"
    >
      <template #loan_id="{ row }">
        <span class="mono">#{{ row.loan_id }}</span>
      </template>

      <template #reader_name="{ row }">
        <div>{{ row.reader_name }}</div>
        <div class="muted mono">{{ row.reader_no }}</div>
      </template>

      <template #title="{ row }">
        <div>{{ row.title }}</div>
        <div class="muted mono">{{ row.item_barcode }} · {{ itemTypeLabel(row.item_type) }}</div>
      </template>

      <template #borrowed_at="{ row }">{{ formatDate(row.borrowed_at) }}</template>

      <template #due_date="{ row }">
        <span :class="{ overdue: row.is_overdue }">{{ formatDate(row.due_date) }}</span>
        <el-tag v-if="row.is_overdue" type="danger" size="small" class="ml">逾期 {{ row.overdue_days }} 天</el-tag>
      </template>

      <template #returned_at="{ row }">{{ formatDate(row.returned_at) }}</template>

      <template #status="{ row }">
        <StatusTag domain="loan_status" :value="row.status" :overdue="row.is_overdue" />
      </template>

      <template #fine_amount="{ row }">
        <template v-if="row.fine_amount">
          ¥{{ formatMoney(row.fine_amount) }}
          <StatusTag v-if="row.fine_status" class="ml" domain="fine_status" :value="row.fine_status" />
          <span v-else class="muted">预估</span>
        </template>
        <span v-else>—</span>
      </template>

      <template #actions="{ row }">
        <ConfirmButton
          v-if="!auth.isReader && row.status === 'ACTIVE'"
          :title="`确认归还《${row.title}》（${row.item_barcode}）？`"
          text="归还"
          type="primary"
          success-message=""
          :on-confirm="() => handleReturn(row)"
        />
        <span v-else class="muted">—</span>
      </template>
    </ProTable>
  </div>
</template>

<style scoped>
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.muted {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.overdue {
  color: var(--el-color-danger);
  font-weight: 600;
}

.ml {
  margin-left: 6px;
}
</style>
