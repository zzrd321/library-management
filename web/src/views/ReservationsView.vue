<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

import ConfirmButton from '@/components/ConfirmButton.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProTable from '@/components/ProTable.vue'
import StatusTag from '@/components/StatusTag.vue'
import type { ProTableColumn, ProTableFetcher, QueryField, RowRecord } from '@/components/types'
import {
  cancelReservation,
  createReservation,
  listMyReservations,
  listReservations,
  releaseExpiredReservations,
  type ReservationQuery,
} from '@/api/modules/reservations'
import { itemTypeLabel } from '@/constants/dict'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/utils/format'

/**
 * 预约管理（T36）。
 *
 * - 读者看本人（`/reservations/me`），馆员/管理员看全馆；
 * - 取消后同一读者可再次预约同一标题（生成列 active_key 置空）；
 * - READY 展示保留期倒计时；到期释放由事件/管理端按钮触发，前端不自行计算状态。
 */
const auth = useAuthStore()

interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)
const releasing = ref(false)

const fetcher: ProTableFetcher = (params) => {
  if (auth.isReader) return listMyReservations(params.page, params.size)
  const query: ReservationQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
    status: (params.status as string) || undefined,
  }
  return listReservations(query)
}

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '读者 / 书名', width: 220 },
  {
    prop: 'status',
    label: '状态',
    type: 'select',
    options: [
      { label: '排队中', value: 'WAITING' },
      { label: '已到书', value: 'READY' },
      { label: '已取消', value: 'CANCELLED' },
      { label: '已借出', value: 'FULFILLED' },
    ],
  },
]

const columns: ProTableColumn[] = [
  { prop: 'reservation_id', label: '预约号', width: 90 },
  { prop: 'title', label: '图书', minWidth: 200 },
  { prop: 'queue_position', label: '位次', width: 80, align: 'right' },
  { prop: 'status', label: '状态', width: 100 },
  { prop: 'created_at', label: '预约时间', width: 140 },
  { prop: 'ready_at', label: '到书时间', width: 140 },
  { prop: 'expire_at', label: '保留至', width: 150 },
]

function onLoaded(value: number): void {
  total.value = value
}

async function handleCancel(row: RowRecord): Promise<void> {
  await cancelReservation(Number(row.reservation_id))
  await tableRef.value?.refresh()
}

async function handleRelease(): Promise<void> {
  releasing.value = true
  try {
    const result = await releaseExpiredReservations()
    ElMessage.success(`已释放 ${result.released ?? 0} 条过期预约`)
    await tableRef.value?.refresh()
  } catch {
    // 403/409 已提示
  } finally {
    releasing.value = false
  }
}

/** 馆员把 READY 预约转成借阅：跳工作台并带入读者证号（T35 页面自动查询）。 */
function goCirculation(row: RowRecord): void {
  window.location.href = `/circulation?card_no=${encodeURIComponent(String(row.reader_no))}`
}

async function reReserve(row: RowRecord): Promise<void> {
  const result = await createReservation({ title_id: Number(row.title_id), reader_id: Number(row.reader_id) })
  ElMessage.success(`已重新预约，排队第 ${result.queue_position ?? '—'} 位`)
  await tableRef.value?.refresh()
}
</script>

<template>
  <div class="page">
    <PageHeader
      :title="auth.isReader ? '我的预约' : '预约管理'"
      :subtitle="`共 ${total} 条 · 取消后可再次预约；READY 保留 3 天（BR-010）`"
    >
      <template v-if="!auth.isReader" #actions>
        <el-button :loading="releasing" @click="handleRelease">释放过期预约</el-button>
      </template>
    </PageHeader>

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="reservation_id"
      empty-text="没有预约记录"
      @loaded="onLoaded"
    >
      <template #reservation_id="{ row }">
        <span class="mono">#{{ row.reservation_id }}</span>
      </template>

      <template #title="{ row }">
        <div>{{ row.title }}</div>
        <div class="muted">
          {{ row.authors ? row.authors + ' · ' : '' }}{{ itemTypeLabel(row.item_type) }}
          <template v-if="!auth.isReader"> · {{ row.reader_name }}（{{ row.reader_no }}）</template>
        </div>
      </template>

      <template #queue_position="{ row }">
        {{ row.queue_position ? `第 ${row.queue_position} 位` : '—' }}
      </template>

      <template #status="{ row }">
        <StatusTag domain="reservation_status" :value="row.status" />
      </template>

      <template #created_at="{ row }">{{ formatDateTime(row.created_at) }}</template>
      <template #ready_at="{ row }">{{ formatDateTime(row.ready_at) }}</template>

      <template #expire_at="{ row }">
        <span>{{ formatDateTime(row.expire_at) }}</span>
      </template>

      <template #actions="{ row }">
        <template v-if="row.status === 'WAITING' || row.status === 'READY'">
          <ConfirmButton
            :title="`确认取消《${row.title}》的预约？取消后可重新预约`"
            text="取消"
            type="danger"
            success-message="已取消"
            :on-confirm="() => handleCancel(row)"
          />
          <el-button
            v-if="!auth.isReader && row.status === 'READY'"
            link
            type="primary"
            size="small"
            @click="goCirculation(row)"
          >
            去借书
          </el-button>
        </template>
        <el-button
          v-else-if="row.status === 'CANCELLED'"
          link
          type="primary"
          size="small"
          @click="reReserve(row)"
        >
          重新预约
        </el-button>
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
</style>
