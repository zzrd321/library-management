<script setup lang="ts">
import { onMounted, ref } from 'vue'

import ConfirmButton from '@/components/ConfirmButton.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProTable from '@/components/ProTable.vue'
import StatusTag from '@/components/StatusTag.vue'
import type { ProTableColumn, ProTableFetcher, QueryField, RowRecord } from '@/components/types'
import {
  getFineSummary,
  listFines,
  payFine,
  type FineItem,
  type FineQuery,
  type FineSummary,
} from '@/api/modules/fines'
import { itemTypeLabel } from '@/constants/dict'
import { formatDateTime, formatMoney } from '@/utils/format'

/**
 * 罚款管理（T36）。
 *
 * - 列表按读者/书名/状态筛选，金额为「元」两位小数（后端已应用封顶 BR-004）；
 * - 缴纳后状态置 PAID 并写 `paid_at`；重复缴纳返回 409 FINE_ALREADY_PAID；
 * - 顶部汇总来自 `/fines/summary`，避免前端自行累加（分页下会算错）。
 */
interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)
const summary = ref<FineSummary | null>(null)

const fetcher: ProTableFetcher = (params) => {
  const query: FineQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
    status: (params.status as string) || undefined,
  }
  return listFines(query)
}

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '读者 / 书名', width: 220 },
  {
    prop: 'status',
    label: '状态',
    type: 'select',
    options: [
      { label: '未缴', value: 'UNPAID' },
      { label: '已缴', value: 'PAID' },
    ],
  },
]

const columns: ProTableColumn[] = [
  { prop: 'fine_id', label: '罚款号', width: 90 },
  { prop: 'reader_name', label: '读者', width: 120 },
  { prop: 'title', label: '图书', minWidth: 190 },
  { prop: 'overdue_days', label: '逾期天数', width: 90, align: 'right' },
  { prop: 'daily_rate', label: '日单价', width: 90, align: 'right' },
  { prop: 'amount', label: '金额', width: 100, align: 'right' },
  { prop: 'status', label: '状态', width: 80 },
  { prop: 'created_at', label: '生成 / 缴纳', width: 160 },
]

function onLoaded(value: number): void {
  total.value = value
}

async function loadSummary(): Promise<void> {
  try {
    summary.value = await getFineSummary()
  } catch {
    summary.value = null
  }
}

async function handlePay(row: RowRecord): Promise<void> {
  const fine = row as unknown as FineItem
  await payFine(fine.fine_id)
  row.status = 'PAID'
  await tableRef.value?.refresh()
  await loadSummary()
}

onMounted(loadSummary)
</script>

<template>
  <div class="page">
    <PageHeader title="罚款管理" :subtitle="`共 ${total} 笔 · 金额为「元」两位小数，已按规则封顶`" />

    <el-row :gutter="14" class="stats">
      <el-col :xs="12" :sm="6">
        <el-card shadow="never">
          <div class="stat__k">未缴笔数</div>
          <div class="stat__v danger">{{ summary?.unpaid_count ?? '—' }}<small>笔</small></div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="never">
          <div class="stat__k">未缴金额</div>
          <div class="stat__v warning">¥{{ formatMoney(summary?.unpaid_amount ?? 0) }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="never">
          <div class="stat__k">本月已缴</div>
          <div class="stat__v success">¥{{ formatMoney(summary?.paid_this_month_amount ?? 0) }}</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="6">
        <el-card shadow="never">
          <div class="stat__k">统计月份</div>
          <div class="stat__v">{{ summary?.month ?? '—' }}</div>
        </el-card>
      </el-col>
    </el-row>

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="fine_id"
      empty-text="没有符合条件的罚款记录"
      @loaded="onLoaded"
    >
      <template #fine_id="{ row }">
        <span class="mono">#{{ row.fine_id }}</span>
      </template>

      <template #reader_name="{ row }">
        <div>{{ row.reader_name }}</div>
        <div class="muted mono">{{ row.reader_no }}</div>
      </template>

      <template #title="{ row }">
        <div>{{ row.title }}</div>
        <div class="muted mono">
          {{ row.item_barcode }} · {{ itemTypeLabel(row.item_type) }}
        </div>
      </template>

      <template #daily_rate="{ row }">¥{{ formatMoney(row.daily_rate) }}</template>

      <template #amount="{ row }">
        <b>¥{{ formatMoney(row.amount) }}</b>
      </template>

      <template #status="{ row }">
        <StatusTag domain="fine_status" :value="row.status" />
      </template>

      <template #created_at="{ row }">
        <div>{{ formatDateTime(row.created_at) }}</div>
        <div class="muted">{{ formatDateTime(row.paid_at) }}</div>
      </template>

      <template #actions="{ row }">
        <ConfirmButton
          v-if="row.status === 'UNPAID'"
          :title="`确认缴纳 ${row.reader_name} 的罚款 ¥${formatMoney(row.amount)}？`"
          text="缴纳"
          type="primary"
          success-message="已缴纳"
          :on-confirm="() => handlePay(row)"
        />
        <span v-else class="muted">—</span>
      </template>
    </ProTable>
  </div>
</template>

<style scoped>
.stats {
  margin-bottom: 14px;
}

.stat__k {
  color: var(--el-text-color-secondary);
  font-size: 12.5px;
  margin-bottom: 4px;
}

.stat__v {
  font-size: 22px;
  font-weight: 600;
  line-height: 1.3;
}

.stat__v small {
  font-size: 12px;
  font-weight: 400;
  margin-left: 2px;
  color: var(--el-text-color-secondary);
}

.danger {
  color: var(--el-color-danger);
}

.warning {
  color: var(--el-color-warning);
}

.success {
  color: var(--el-color-success);
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.muted {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
</style>
