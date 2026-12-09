<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import { listMyFines, type FineItem } from '@/api/modules/fines'
import { listMyLoans, type LoanItem } from '@/api/modules/loans'
import { listMyReservations, type ReservationItem } from '@/api/modules/reservations'
import { readerCategoryLabel, itemTypeLabel } from '@/constants/dict'
import { useAuthStore } from '@/stores/auth'
import { formatDate, formatDateTime, formatMoney, formatText } from '@/utils/format'

/**
 * 个人中心（T37，读者）。
 *
 * 四个 Tab：我的借阅 / 我的预约 / 我的罚款 / 我的借阅证。
 * 数据全部走读者本人接口（后端按 token 强制范围），读者不能自助缴费（FR-015）。
 */
const auth = useAuthStore()
const tab = ref<'loans' | 'reservations' | 'fines' | 'card'>('loans')
const loading = ref(false)

const loans = ref<LoanItem[]>([])
const loanTotal = ref(0)
const reservations = ref<ReservationItem[]>([])
const reservationTotal = ref(0)
const fines = ref<FineItem[]>([])
const fineTotal = ref(0)
const fineUnpaidCount = computed(() => fines.value.filter((item) => item.status === 'UNPAID').length)

async function load(): Promise<void> {
  loading.value = true
  try {
    const [loanPage, reservationPage, finePage] = await Promise.all([
      listMyLoans(1, 20),
      listMyReservations(1, 20),
      listMyFines(1, 20),
    ])
    loans.value = loanPage.items
    loanTotal.value = loanPage.total
    reservations.value = reservationPage.items
    reservationTotal.value = reservationPage.total
    fines.value = finePage.items
    fineTotal.value = finePage.total
  } catch {
    // 401 已由拦截器处理
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="个人中心" subtitle="本人借阅、预约、罚款与借阅证；数据以服务端为准" />

    <el-card shadow="never" class="id-card" v-loading="loading">
      <div class="id-card__main">
        <div class="id-card__name">
          {{ formatText(auth.user?.name) }}
          <span class="mono muted">{{ formatText(auth.user?.readerNo) }}</span>
        </div>
        <div class="id-card__meta">
          {{ readerCategoryLabel(auth.user?.readerCategory) }} ·
          借阅证 <span class="mono">{{ formatText(auth.user?.cardNo, '未办证') }}</span>
          <StatusTag
            v-if="auth.user?.cardNo"
            class="ml"
            domain="card_status"
            :value="auth.user?.cardStatus ?? undefined"
          />
        </div>
      </div>
      <div class="id-card__stats">
        <div class="chip">借阅 <b>{{ loanTotal }}</b></div>
        <div class="chip">预约 <b>{{ reservationTotal }}</b></div>
        <div class="chip">未缴罚款 <b>{{ fineUnpaidCount }}</b></div>
      </div>
    </el-card>

    <el-tabs v-model="tab">
      <el-tab-pane :label="`我的借阅（${loanTotal}）`" name="loans">
        <el-table :data="loans" border size="small" empty-text="还没有借阅记录">
          <el-table-column prop="item_barcode" label="条码" width="140">
            <template #default="{ row }"><span class="mono">{{ row.item_barcode }}</span></template>
          </el-table-column>
          <el-table-column prop="title" label="书名" min-width="220" show-overflow-tooltip />
          <el-table-column prop="borrowed_at" label="借出" width="116">
            <template #default="{ row }">{{ formatDate(row.borrowed_at) }}</template>
          </el-table-column>
          <el-table-column prop="due_date" label="应还" width="170">
            <template #default="{ row }">
              {{ formatDate(row.due_date) }}
              <el-tag v-if="row.is_overdue" type="danger" size="small" class="ml">
                逾期 {{ row.overdue_days }} 天
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="110">
            <template #default="{ row }">
              <StatusTag domain="loan_status" :value="row.status" :overdue="row.is_overdue" />
            </template>
          </el-table-column>
          <el-table-column label="罚款" width="110" align="right">
            <template #default="{ row }">
              {{ row.fine_amount ? `¥${formatMoney(row.fine_amount)}` : '—' }}
            </template>
          </el-table-column>
        </el-table>
        <el-text type="info" size="small" class="tip">借还由馆员在工作台办理，读者不能自助借还。</el-text>
      </el-tab-pane>

      <el-tab-pane :label="`我的预约（${reservationTotal}）`" name="reservations">
        <el-table :data="reservations" border size="small" empty-text="还没有预约">
          <el-table-column prop="title" label="图书" min-width="220" show-overflow-tooltip />
          <el-table-column label="类型" width="110">
            <template #default="{ row }">{{ itemTypeLabel(row.item_type) }}</template>
          </el-table-column>
          <el-table-column prop="queue_position" label="位次" width="80" align="right">
            <template #default="{ row }">{{ row.queue_position ? `第 ${row.queue_position} 位` : '—' }}</template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <StatusTag domain="reservation_status" :value="row.status" />
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="预约时间" width="150">
            <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
          </el-table-column>
          <el-table-column prop="expire_at" label="保留至" width="150">
            <template #default="{ row }">{{ formatDateTime(row.expire_at) }}</template>
          </el-table-column>
        </el-table>
        <el-text type="info" size="small" class="tip">到书后保留 3 天（BR-010），过期自动释放。</el-text>
      </el-tab-pane>

      <el-tab-pane :label="`我的罚款（${fineTotal}）`" name="fines">
        <el-table :data="fines" border size="small" empty-text="没有罚款记录">
          <el-table-column prop="loan_id" label="借阅号" width="100">
            <template #default="{ row }"><span class="mono">#{{ row.loan_id }}</span></template>
          </el-table-column>
          <el-table-column prop="title" label="图书" min-width="220" show-overflow-tooltip />
          <el-table-column prop="overdue_days" label="逾期天数" width="100" align="right" />
          <el-table-column label="金额" width="110" align="right">
            <template #default="{ row }"><b>¥{{ formatMoney(row.amount) }}</b></template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <StatusTag domain="fine_status" :value="row.status" />
            </template>
          </el-table-column>
          <el-table-column prop="paid_at" label="缴纳时间" width="150">
            <template #default="{ row }">{{ formatDateTime(row.paid_at) }}</template>
          </el-table-column>
        </el-table>
        <el-text type="info" size="small" class="tip">读者不能自助缴费（FR-015），请到馆缴纳。</el-text>
      </el-tab-pane>

      <el-tab-pane label="我的借阅证" name="card">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="借阅证号">
            <span class="mono">{{ formatText(auth.user?.cardNo, '未办证') }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <StatusTag
              v-if="auth.user?.cardNo"
              domain="card_status"
              :value="auth.user?.cardStatus ?? undefined"
            />
            <span v-else>—</span>
          </el-descriptions-item>
          <el-descriptions-item label="读者号">
            <span class="mono">{{ formatText(auth.user?.readerNo) }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="读者分类">
            {{ readerCategoryLabel(auth.user?.readerCategory) }}
          </el-descriptions-item>
        </el-descriptions>
        <el-text type="info" size="small" class="tip">
          挂失、补办、注销请到馆办理；一人至多一张有效证（BR-001）。
        </el-text>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.id-card :deep(.el-card__body) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.id-card {
  margin-bottom: 16px;
}

.id-card__name {
  font-size: 20px;
  font-weight: 600;
}

.id-card__meta {
  margin-top: 4px;
  color: var(--el-text-color-regular);
  font-size: 13px;
}

.id-card__stats {
  display: flex;
  gap: 10px;
}

.chip {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  border-radius: 8px;
  padding: 6px 12px;
  font-size: 13px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.muted {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  margin-left: 6px;
}

.ml {
  margin-left: 6px;
}

.tip {
  display: block;
  margin-top: 10px;
}
</style>
