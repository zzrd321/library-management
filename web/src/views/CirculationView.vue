<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import ConfirmButton from '@/components/ConfirmButton.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import { getItemByBarcode, type ItemDetail } from '@/api/modules/catalog'
import {
  borrowBook,
  listLoans,
  returnBook,
  type LoanItem,
} from '@/api/modules/loans'
import { getReaderByCard, type ReaderWorkbenchCard } from '@/api/modules/readers'
import { itemTypeLabel, readerCategoryLabel } from '@/constants/dict'
import { formatDate, formatMoney, formatText } from '@/utils/format'

/**
 * 借还工作台（T35，全组关键路径）。
 *
 * 三步：① 扫证号 → 读者卡（额度/在借/逾期/欠费/预约）② 扫条码 → 副本卡
 * ③ 借出 / 在下方在借列表点归还。所有判定以后端为准，前端只禁用明显不可操作的按钮，
 * 失败原因由 http 拦截器统一提示（409 业务码如 CARD_NOT_ACTIVE / BORROW_LIMIT_EXCEEDED）。
 */
const cardInput = ref<HTMLInputElement | null>(null)
const barcodeInput = ref<HTMLInputElement | null>(null)

const cardNo = ref('')
const barcode = ref('')
const reader = ref<ReaderWorkbenchCard | null>(null)
const item = ref<ItemDetail | null>(null)
const loans = ref<LoanItem[]>([])
const readerLoading = ref(false)
const itemLoading = ref(false)
const loansLoading = ref(false)
const borrowing = ref(false)

const cardUsable = computed(() => reader.value?.card_status === 'ACTIVE')
const quotaLeft = computed(() => {
  if (!reader.value) return 0
  return reader.value.max_books - reader.value.active_count
})
const canBorrow = computed(
  () =>
    !!reader.value &&
    !!item.value &&
    cardUsable.value &&
    item.value.status === 'AVAILABLE' &&
    quotaLeft.value > 0 &&
    reader.value.overdue_count === 0,
)
const blockReason = computed(() => {
  if (!reader.value) return '请先查询读者'
  if (!item.value) return '请再扫描副本条码'
  if (!cardUsable.value) return `借阅证状态为「${reader.value.card_status}」，不能借阅（仍可归还）`
  if (reader.value.overdue_count > 0) return `存在超期未还 ${reader.value.overdue_count} 本，请先归还`
  if (quotaLeft.value <= 0) return `已达借阅上限 ${reader.value.max_books} 本`
  if (item.value.status !== 'AVAILABLE') return `该副本当前不可借（${item.value.status}）`
  return ''
})

async function queryReader(): Promise<void> {
  const value = cardNo.value.trim()
  if (!value) {
    ElMessage.warning('请输入借阅证号')
    return
  }
  readerLoading.value = true
  reader.value = null
  loans.value = []
  try {
    reader.value = await getReaderByCard(value.toUpperCase())
    await loadLoans()
    await nextTick()
    barcodeInput.value?.focus()
  } catch {
    // 404 / 403 已由拦截器提示，保持空态
  } finally {
    readerLoading.value = false
  }
}

async function queryItem(): Promise<void> {
  const value = barcode.value.trim()
  if (!value) {
    ElMessage.warning('请输入副本条码')
    return
  }
  itemLoading.value = true
  item.value = null
  try {
    item.value = await getItemByBarcode(value.toUpperCase())
  } catch {
    // 404 已提示
  } finally {
    itemLoading.value = false
  }
}

async function loadLoans(): Promise<void> {
  if (!reader.value) return
  loansLoading.value = true
  try {
    const page = await listLoans({
      page: 1,
      size: 20,
      reader_id: reader.value.reader_id,
      status: 'ACTIVE',
    })
    loans.value = page.items
  } finally {
    loansLoading.value = false
  }
}

async function handleBorrow(): Promise<void> {
  if (!reader.value || !item.value) return
  try {
    await ElMessageBox.confirm(
      `读者：${reader.value.name}（${reader.value.reader_no}）\n图书：${item.value.title} / ${item.value.barcode}\n借期：${reader.value.loan_days} 天`,
      '确认借出',
      { confirmButtonText: '确认借出', cancelButtonText: '取消', type: 'info' },
    )
  } catch {
    return
  }
  borrowing.value = true
  try {
    const result = await borrowBook({
      card_no: reader.value.card_no,
      barcode: item.value.barcode,
    })
    ElMessage.success(`借出成功，应还日期 ${formatDate(result.due_date)}`)
    barcode.value = ''
    item.value = null
    await queryReader()
  } catch {
    // 409 业务码已提示（CARD_NOT_ACTIVE / BORROW_LIMIT_EXCEEDED / ITEM_NOT_AVAILABLE …）
  } finally {
    borrowing.value = false
  }
}

async function handleReturn(row: unknown): Promise<void> {
  if (!reader.value) return
  const loan = row as LoanItem
  const result = await returnBook(loan.loan_id, reader.value.reader_id)
  const disposition =
    result.item_disposition === 'AVAILABLE'
      ? '副本已回到可借'
      : `副本已为预约读者保留（${result.item_disposition}）`
  if (result.overdue_days > 0) {
    await ElMessageBox.alert(
      `逾期 ${result.overdue_days} 天，产生罚款 ¥${formatMoney(result.fine_amount)}（${result.fine_status ?? '未缴'}）。\n${disposition}`,
      '归还完成',
      { type: 'warning', confirmButtonText: '知道了' },
    )
  } else {
    ElMessage.success(`已归还，${disposition}`)
  }
  await queryReader()
}

function reset(): void {
  cardNo.value = ''
  barcode.value = ''
  reader.value = null
  item.value = null
  loans.value = []
  void nextTick(() => cardInput.value?.focus())
}

onMounted(() => {
  cardInput.value?.focus()
})
</script>

<template>
  <div class="page">
    <PageHeader
      title="借还工作台"
      subtitle="扫证号 → 扫条码 → 借出/归还；所有失败都会给出后端原因"
    >
      <template #actions>
        <el-button @click="reset">清空</el-button>
      </template>
    </PageHeader>

    <el-row :gutter="16">
      <el-col :xs="24" :lg="12">
        <el-card v-loading="readerLoading" shadow="never" class="pane">
          <template #header>
            <div class="pane__head">
              <span class="pane__no">1</span>
              <span>读者</span>
              <el-text type="info" size="small">输入借阅证号后回车</el-text>
            </div>
          </template>

          <div class="scan">
            <el-input
              ref="cardInput"
              v-model="cardNo"
              placeholder="借阅证号，如 C202600001"
              clearable
              @keyup.enter="queryReader"
            />
            <el-button type="primary" @click="queryReader">查询</el-button>
          </div>

          <el-descriptions v-if="reader" :column="2" border size="small">
            <el-descriptions-item label="姓名">
              <b>{{ reader.name }}</b>
              <span class="muted mono">{{ reader.reader_no }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="借阅证">
              <span class="mono">{{ reader.card_no }}</span>
              <StatusTag class="ml" domain="card_status" :value="reader.card_status" />
            </el-descriptions-item>
            <el-descriptions-item label="读者分类">
              {{ readerCategoryLabel(reader.reader_category) }}
            </el-descriptions-item>
            <el-descriptions-item label="额度">
              {{ reader.active_count }} / {{ reader.max_books }}
              <el-tag v-if="quotaLeft <= 0" class="ml" type="danger" size="small">已满</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="逾期">
              <el-tag v-if="reader.overdue_count" type="danger" size="small">
                {{ reader.overdue_count }} 本，最长 {{ reader.max_overdue_days }} 天
              </el-tag>
              <span v-else>无</span>
            </el-descriptions-item>
            <el-descriptions-item label="未缴罚款">
              ¥{{ formatMoney(reader.unpaid_amount) }}
            </el-descriptions-item>
            <el-descriptions-item label="有效预约">
              {{ reader.active_reservations }} 个
            </el-descriptions-item>
            <el-descriptions-item label="借期">{{ reader.loan_days }} 天</el-descriptions-item>
          </el-descriptions>

          <el-alert
            v-if="reader && !cardUsable"
            class="alert"
            type="error"
            :closable="false"
            show-icon
            :title="`借阅证状态为「${reader.card_status}」，不能借阅（仍可归还，BR-012）`"
          />
          <el-alert
            v-if="reader && reader.overdue_count"
            class="alert"
            type="error"
            :closable="false"
            show-icon
            title="存在超期未还图书，需先归还才能继续借阅（BR-005）"
          />
          <el-alert
            v-if="reader && quotaLeft <= 0"
            class="alert"
            type="warning"
            :closable="false"
            show-icon
            :title="`已达借阅上限 ${reader.max_books} 本（BR-002）`"
          />
          <el-alert
            v-if="reader && reader.unpaid_amount > 0"
            class="alert"
            type="warning"
            :closable="false"
            show-icon
            :title="`有未缴罚款 ¥${formatMoney(reader.unpaid_amount)}（按 Q7 裁决不阻断借阅）`"
          />

          <el-empty v-if="!reader" description="示例证号：C202600001（正常）" :image-size="60" />
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card v-loading="itemLoading" shadow="never" class="pane">
          <template #header>
            <div class="pane__head">
              <span class="pane__no">2</span>
              <span>图书副本</span>
              <el-text type="info" size="small">扫码或输入条码后回车</el-text>
            </div>
          </template>

          <div class="scan">
            <el-input
              ref="barcodeInput"
              v-model="barcode"
              placeholder="条码，如 B202600001"
              clearable
              @keyup.enter="queryItem"
            />
            <el-button type="primary" @click="queryItem">查询</el-button>
          </div>

          <el-descriptions v-if="item" :column="1" border size="small">
            <el-descriptions-item label="书名">{{ item.title }}</el-descriptions-item>
            <el-descriptions-item label="作者">{{ formatText(item.authors) }}</el-descriptions-item>
            <el-descriptions-item label="条码">
              <span class="mono">{{ item.barcode }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="状态">
              <StatusTag domain="item_status" :value="item.status" />
            </el-descriptions-item>
            <el-descriptions-item label="馆藏位置">{{ formatText(item.location) }}</el-descriptions-item>
            <el-descriptions-item label="类型">
              {{ itemTypeLabel(item.item_type) }}
              <span v-if="item.edition" class="muted">· {{ item.edition }}</span>
            </el-descriptions-item>
          </el-descriptions>

          <el-alert
            v-if="item && item.status !== 'AVAILABLE'"
            class="alert"
            type="error"
            :closable="false"
            show-icon
            :title="`该副本不可借（${item.status}）`"
          />

          <el-empty v-if="!item" description="示例条码：B202600001（可借）" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <div class="borrow-bar">
      <el-button type="primary" size="large" :loading="borrowing" :disabled="!canBorrow" @click="handleBorrow">
        ③ 借出
      </el-button>
      <el-text :type="canBorrow ? 'success' : 'info'" size="small">
        {{ canBorrow ? '条件满足，可借出' : blockReason }}
      </el-text>
    </div>

    <el-card v-if="reader" v-loading="loansLoading" shadow="never" class="loans">
      <template #header>
        <div class="pane__head">
          <span>该读者在借（{{ loans.length }}）</span>
          <el-text type="info" size="small">归还后自动结算罚款并处理预约分配</el-text>
        </div>
      </template>

      <el-table :data="loans" border size="small" empty-text="该读者当前没有在借图书">
        <el-table-column prop="item_barcode" label="条码" width="110">
          <template #default="{ row }">
            <span class="mono">{{ row.item_barcode }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="书名" min-width="200" show-overflow-tooltip />
        <el-table-column prop="borrowed_at" label="借出" width="110">
          <template #default="{ row }">{{ formatDate(row.borrowed_at) }}</template>
        </el-table-column>
        <el-table-column prop="due_date" label="应还" width="150">
          <template #default="{ row }">
            {{ formatDate(row.due_date) }}
            <el-tag v-if="row.is_overdue" type="danger" size="small" class="ml">
              逾期 {{ row.overdue_days }} 天
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预估罚款" width="110" align="right">
          <template #default="{ row }">
            {{ row.fine_amount ? `¥${formatMoney(row.fine_amount)}` : '—' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="right">
          <template #default="{ row }">
            <ConfirmButton
              :title="`确认归还《${row.title}》（${row.item_barcode}）？`"
              text="归还"
              type="primary"
              success-message=""
              :on-confirm="() => handleReturn(row)"
            />
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<style scoped>
.pane {
  margin-bottom: 16px;
}

.pane__head {
  display: flex;
  gap: 8px;
  align-items: center;
}

.pane__no {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--el-color-primary-light-8);
  color: var(--el-color-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

.scan {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}

.alert {
  margin-top: 10px;
}

.borrow-bar {
  display: flex;
  gap: 12px;
  align-items: center;
  margin: 4px 0 16px;
}

.loans {
  margin-bottom: 24px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.muted {
  color: var(--el-text-color-secondary);
  margin-left: 6px;
  font-size: 12px;
}

.ml {
  margin-left: 6px;
}
</style>
