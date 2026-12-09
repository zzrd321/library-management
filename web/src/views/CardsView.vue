<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'

import ConfirmButton from '@/components/ConfirmButton.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProTable from '@/components/ProTable.vue'
import StatusTag from '@/components/StatusTag.vue'
import type { ProTableColumn, ProTableFetcher, QueryField, RowRecord } from '@/components/types'
import {
  cancelCard,
  issueCard,
  listCards,
  reissueCard,
  updateCardStatus,
  type CardQuery,
  type CardStatusTarget,
} from '@/api/modules/cards'
import { listReaders } from '@/api/modules/readers'
import { CARD_STATUS_OPTIONS } from '@/constants/dict'
import { formatDate } from '@/utils/format'

/**
 * 借阅证管理（T33，仅系统管理员）。
 *
 * 状态机：ACTIVE ⇄ LOST/FROZEN；CANCELLED 为终态，只能通过「注销」进入，
 * 注销后同一读者可重新办证（生成列 `active_reader_id` 置空，BR-001/UC-002 2a）。
 * 所有写操作走 ConfirmButton，确认文案带证号/读者姓名，防误操作。
 */
interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)

const fetcher: ProTableFetcher = (params) => {
  const query: CardQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
    status: (params.status as CardQuery['status']) || undefined,
    reader_no: (params.reader_no as string) || undefined,
  }
  return listCards(query)
}

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '证号 / 学号 / 姓名', width: 220 },
  { prop: 'status', label: '状态', type: 'select', options: CARD_STATUS_OPTIONS },
  { prop: 'reader_no', label: '学号', type: 'input', placeholder: '按学号精确筛选', width: 180 },
]

const columns: ProTableColumn[] = [
  { prop: 'card_no', label: '证号', width: 150 },
  { prop: 'reader_name', label: '读者', minWidth: 140 },
  { prop: 'status', label: '状态', width: 96 },
  {
    prop: 'issued_at',
    label: '办理日期',
    width: 116,
    formatter: (_row, value) => formatDate(value as string),
  },
  {
    prop: 'updated_at',
    label: '状态变更',
    width: 116,
    formatter: (_row, value) => formatDate(value as string),
  },
]

function onLoaded(value: number): void {
  total.value = value
}

/* -------------------------------- 行内操作 -------------------------------- */
async function changeStatus(row: RowRecord, status: CardStatusTarget): Promise<void> {
  await updateCardStatus(Number(row.card_id), status)
  await tableRef.value?.refresh()
}

async function handleReissue(row: RowRecord): Promise<void> {
  const card = await reissueCard(Number(row.card_id))
  ElMessage.success(`已补办新证：${card.card_no}`)
  await tableRef.value?.refresh()
}

async function handleCancel(row: RowRecord): Promise<void> {
  await cancelCard(Number(row.card_id))
  await tableRef.value?.refresh()
}

/* ------------------------------ 按读者号办证 ------------------------------ */
const issueOpen = ref(false)
const issueReaderNo = ref('')
const issueLoading = ref(false)

const canSubmitIssue = computed(() => issueReaderNo.value.trim().length > 0)

async function submitIssue(): Promise<void> {
  const readerNo = issueReaderNo.value.trim()
  if (!readerNo) return
  issueLoading.value = true
  try {
    const page = await listReaders({ page: 1, size: 20, keyword: readerNo })
    const reader = page.items.find((item) => item.reader_no === readerNo)
    if (!reader) {
      ElMessage.error(`未找到读者号 ${readerNo}`)
      return
    }
    if (reader.card_no && reader.card_status !== 'CANCELLED') {
      ElMessage.warning(`该读者已有有效借阅证 ${reader.card_no}，一人仅可持一张`)
      return
    }
    const card = await issueCard(reader.reader_id)
    ElMessage.success(`已为 ${reader.name} 办证：${card.card_no}`)
    issueOpen.value = false
    issueReaderNo.value = ''
    await tableRef.value?.refresh()
  } catch {
    // 409 ACTIVE_CARD_EXISTS 等已由拦截器提示
  } finally {
    issueLoading.value = false
  }
}
</script>

<template>
  <div class="page">
    <PageHeader
      title="借阅证管理"
      :subtitle="`共 ${total} 张 · 注销为终态，注销后读者可重新办证（生成列保证唯一）`"
    >
      <template #actions>
        <el-button type="primary" @click="issueOpen = true">按读者号办证</el-button>
      </template>
    </PageHeader>

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="card_id"
      empty-text="没有符合条件的借阅证"
      @loaded="onLoaded"
    >
      <template #card_no="{ row }">
        <span class="mono">{{ row.card_no }}</span>
      </template>

      <template #reader_name="{ row }">
        <div>{{ row.reader_name }}</div>
        <div class="muted mono">{{ row.reader_no }}</div>
      </template>

      <template #status="{ row }">
        <StatusTag domain="card_status" :value="row.status as string" />
      </template>

      <template #actions="{ row }">
        <template v-if="row.status === 'ACTIVE'">
          <ConfirmButton
            :title="`确认挂失借阅证 ${row.card_no}？挂失后不能借阅，但仍可归还（BR-012）`"
            text="挂失"
            type="warning"
            success-message="已挂失"
            :on-confirm="() => changeStatus(row, 'LOST')"
          />
          <ConfirmButton
            :title="`确认冻结借阅证 ${row.card_no}？冻结期间不能借阅`"
            text="冻结"
            type="warning"
            success-message="已冻结"
            :on-confirm="() => changeStatus(row, 'FROZEN')"
          />
        </template>

        <ConfirmButton
          v-if="row.status === 'LOST' || row.status === 'FROZEN'"
          :title="`确认恢复借阅证 ${row.card_no} 为正常状态？`"
          text="恢复"
          type="primary"
          success-message="已恢复正常"
          :on-confirm="() => changeStatus(row, 'ACTIVE')"
        />

        <ConfirmButton
          v-if="row.status !== 'ACTIVE'"
          :title="`确认为 ${row.reader_name} 补办新证？旧证 ${row.card_no} 将置为已注销`"
          text="补办"
          type="primary"
          success-message=""
          :on-confirm="() => handleReissue(row)"
        />

        <ConfirmButton
          v-if="row.status !== 'CANCELLED'"
          :title="`确认注销 ${row.card_no}（${row.reader_name}）？注销后读者可重新办证；有未还图书时会被拒绝`"
          text="注销"
          type="danger"
          success-message="已注销"
          :on-confirm="() => handleCancel(row)"
        />
      </template>
    </ProTable>

    <el-dialog v-model="issueOpen" title="按读者号办证" width="440px">
      <el-form label-width="72px" @submit.prevent="submitIssue">
        <el-form-item label="读者号">
          <el-input
            v-model="issueReaderNo"
            placeholder="输入学号/工号，如 2024003"
            clearable
            @keyup.enter="submitIssue"
          />
        </el-form-item>
        <el-text type="info" size="small">
          仅未持有效借阅证的读者可办理；已有有效证返回 409 ACTIVE_CARD_EXISTS。
        </el-text>
      </el-form>
      <template #footer>
        <el-button @click="issueOpen = false">取消</el-button>
        <el-button type="primary" :loading="issueLoading" :disabled="!canSubmitIssue" @click="submitIssue">
          办证
        </el-button>
      </template>
    </el-dialog>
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
