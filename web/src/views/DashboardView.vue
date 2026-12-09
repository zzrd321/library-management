<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import ChartCard from '@/components/ChartCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import {
  fetchCategories,
  fetchOverdue,
  fetchOverview,
  fetchTopBooks,
  fetchTrend,
  type CategoryStat,
  type OverdueRow,
  type StatsOverview,
  type TopBook,
  type TrendPoint,
} from '@/api/modules/stats'
import { listMyFines } from '@/api/modules/fines'
import { listLoans, type LoanItem } from '@/api/modules/loans'
import { listMyReservations } from '@/api/modules/reservations'
import { useAuthStore } from '@/stores/auth'
import { buildCategoryPieOption, buildTopBooksOption, buildTrendOption } from '@/utils/charts'
import { formatDate, formatMoney } from '@/utils/format'

/**
 * 仪表盘（T32）。
 *
 * 馆员/管理员：全馆 6 项指标 + 借还趋势 + 分类占比 + TOP10 + 逾期清单（真实 `/stats/*`）。
 * 读者：后端 `/stats/*` 返回 403，因此改用「本人三个列表接口的 total」组装个人视图，
 *       不做任何业务计算，也不展示全馆数据（避免越权信息泄露）。
 */
const auth = useAuthStore()

const loading = ref(false)
const overview = ref<StatsOverview | null>(null)
const trend = ref<TrendPoint[]>([])
const categories = ref<CategoryStat[]>([])
const topBooks = ref<TopBook[]>([])
const overdue = ref<OverdueRow[]>([])

const myLoans = ref<LoanItem[]>([])
const myLoanTotal = ref(0)
const myReservationTotal = ref(0)
const myUnpaidCount = ref(0)
const myUnpaidAmount = ref(0)

const trendDays = ref(30)

const cards = computed(() => {
  if (!overview.value) return []
  const data = overview.value
  return [
    { label: '在借总数', value: data.active_loans, unit: '本', tone: 'primary' },
    { label: '今日借出', value: data.today_borrowed, unit: '本', tone: 'success' },
    { label: '今日归还', value: data.today_returned, unit: '本', tone: 'success' },
    { label: '逾期未还', value: data.overdue_loans, unit: '本', tone: 'danger' },
    { label: '未缴罚款', value: data.unpaid_fines, unit: '笔', tone: 'warning' },
    { label: '预约排队', value: data.waiting_reservations, unit: '人', tone: 'primary' },
  ]
})

const collection = computed(() => overview.value
  ? `馆藏 ${overview.value.item_count} 册（可借 ${overview.value.available_item_count}） · 书目 ${overview.value.title_count} 种 · 读者 ${overview.value.reader_count} 位`
  : '')

const trendOption = computed(() => buildTrendOption(trend.value))
const categoryOption = computed(() => buildCategoryPieOption(categories.value))
const topBooksOption = computed(() => buildTopBooksOption(topBooks.value))
const hasTrend = computed(() => trend.value.some((point) => point.borrowed || point.returned))
const hasCategories = computed(() => categories.value.some((item) => item.borrow_count))

async function loadStaff(): Promise<void> {
  loading.value = true
  try {
    const [ov, tr, cat, top, od] = await Promise.all([
      fetchOverview(),
      fetchTrend(trendDays.value),
      fetchCategories(),
      fetchTopBooks(10),
      fetchOverdue(10),
    ])
    overview.value = ov
    trend.value = tr
    categories.value = cat
    topBooks.value = top
    overdue.value = od
  } catch {
    // 403/网络错误已由拦截器提示
  } finally {
    loading.value = false
  }
}

async function loadReader(): Promise<void> {
  loading.value = true
  try {
    const [loans, reservations, fines] = await Promise.all([
      listLoans({ page: 1, size: 5 }),
      listMyReservations(1, 1),
      listMyFines(1, 100),
    ])
    myLoans.value = loans.items
    myLoanTotal.value = loans.total
    myReservationTotal.value = reservations.total
    // 只统计未缴罚款；已缴记录仍会出现在 /fines/me 中，不能直接累加（BUG-004）
    const unpaid = fines.items.filter((item) => item.status === 'UNPAID')
    myUnpaidCount.value = unpaid.length
    myUnpaidAmount.value = unpaid.reduce((sum, item) => sum + item.amount, 0)
  } catch {
    // 落地失败时保持空态
  } finally {
    loading.value = false
  }
}

function refresh(): void {
  void (auth.isReader ? loadReader() : loadStaff())
}

onMounted(() => {
  if (auth.isReader) {
    void loadReader()
  } else {
    void loadStaff()
  }
})
</script>

<template>
  <div class="page">
    <PageHeader
      title="仪表盘"
      :subtitle="auth.isReader ? '本人借阅概览（全馆统计仅馆员可见）' : `数据截至 ${overview?.generated_at ?? '—'} · ${collection}`"
    >
      <template #actions>
        <el-button :loading="loading" @click="refresh">刷新</el-button>
      </template>
    </PageHeader>

    <!-- 馆员 / 管理员 -->
    <template v-if="!auth.isReader">
      <el-row :gutter="14" class="stats">
        <el-col v-for="card in cards" :key="card.label" :xs="12" :sm="8" :lg="4">
          <el-card shadow="never" class="stat">
            <div class="stat__k">{{ card.label }}</div>
            <div class="stat__v" :class="card.tone">
              {{ card.value }}<small>{{ card.unit }}</small>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="14">
        <el-col :xs="24" :lg="15">
          <el-card shadow="never" class="block">
            <template #header>
              <div class="block__head">
                <span>借还趋势</span>
                <el-radio-group v-model="trendDays" size="small" @change="loadStaff">
                  <el-radio-button :value="7">近 7 天</el-radio-button>
                  <el-radio-button :value="30">近 30 天</el-radio-button>
                </el-radio-group>
              </div>
            </template>
            <ChartCard
              :option="trendOption"
              :loading="loading"
              :empty="!loading && !hasTrend"
              empty-text="所选区间内没有借还记录"
              :height="300"
            />
          </el-card>
        </el-col>
        <el-col :xs="24" :lg="9">
          <el-card shadow="never" class="block">
            <template #header><span>借阅分类占比</span></template>
            <ChartCard
              :option="categoryOption"
              :loading="loading"
              :empty="!loading && !hasCategories"
              empty-text="还没有借阅记录"
              :height="300"
            />
          </el-card>
        </el-col>
      </el-row>

      <el-row :gutter="14">
        <el-col :xs="24" :lg="12">
          <el-card shadow="never" class="block">
            <template #header><span>热门图书 TOP10</span></template>
            <ChartCard
              :option="topBooksOption"
              :loading="loading"
              :empty="!loading && topBooks.length === 0"
              empty-text="还没有借阅数据"
              :height="340"
            />
          </el-card>
        </el-col>

        <el-col :xs="24" :lg="12">
          <el-card shadow="never" class="block">
            <template #header>
              <div class="block__head">
                <span>逾期清单</span>
                <el-text type="info" size="small">最多 10 条</el-text>
              </div>
            </template>
            <el-table :data="overdue" border size="small" empty-text="当前没有逾期">
              <el-table-column prop="reader_name" label="读者" min-width="110">
                <template #default="{ row }">
                  <div>{{ row.reader_name }}</div>
                  <div class="muted mono">{{ row.reader_no }}</div>
                </template>
              </el-table-column>
              <el-table-column prop="title" label="书名" min-width="150" show-overflow-tooltip />
              <el-table-column prop="due_date" label="应还" width="106">
                <template #default="{ row }">{{ formatDate(row.due_date) }}</template>
              </el-table-column>
              <el-table-column label="逾期" width="86" align="right">
                <template #default="{ row }">
                  <el-tag type="danger" size="small">{{ row.overdue_days }} 天</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="预估罚款" width="100" align="right">
                <template #default="{ row }">
                  <template v-if="row.estimated_fine > 0">¥{{ formatMoney(row.estimated_fine) }}</template>
                  <span v-else class="muted">—</span>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>
    </template>

    <!-- 读者 -->
    <template v-else>
      <el-row :gutter="14" class="stats">
        <el-col :xs="12" :sm="6">
          <el-card shadow="never" class="stat">
            <div class="stat__k">我的借阅</div>
            <div class="stat__v primary">{{ myLoanTotal }}<small>条</small></div>
          </el-card>
        </el-col>
        <el-col :xs="12" :sm="6">
          <el-card shadow="never" class="stat">
            <div class="stat__k">我的预约</div>
            <div class="stat__v primary">{{ myReservationTotal }}<small>个</small></div>
          </el-card>
        </el-col>
        <el-col :xs="12" :sm="6">
          <el-card shadow="never" class="stat">
            <div class="stat__k">未缴罚款</div>
            <div class="stat__v warning">{{ myUnpaidCount }}<small>笔</small></div>
          </el-card>
        </el-col>
        <el-col :xs="12" :sm="6">
          <el-card shadow="never" class="stat">
            <div class="stat__k">未缴金额</div>
            <div class="stat__v danger">¥{{ formatMoney(myUnpaidAmount) }}</div>
          </el-card>
        </el-col>
      </el-row>

      <el-card shadow="never" class="block">
        <template #header>
          <div class="block__head">
            <span>最近借阅</span>
            <el-button link type="primary" @click="$router.push('/loans')">查看全部</el-button>
          </div>
        </template>
        <el-table :data="myLoans" border size="small" empty-text="还没有借阅记录">
          <el-table-column prop="item_barcode" label="条码" width="130">
            <template #default="{ row }">
              <span class="mono">{{ row.item_barcode }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="title" label="书名" min-width="200" show-overflow-tooltip />
          <el-table-column prop="borrowed_at" label="借出" width="110">
            <template #default="{ row }">{{ formatDate(row.borrowed_at) }}</template>
          </el-table-column>
          <el-table-column prop="due_date" label="应还" width="160">
            <template #default="{ row }">
              {{ formatDate(row.due_date) }}
              <el-tag v-if="row.is_overdue" type="danger" size="small" class="ml">
                逾期 {{ row.overdue_days }} 天
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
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
        <el-text type="info" size="small" class="tip">
          读者不展示全馆统计（接口按角色裁剪，BR-016）；以上数据来自本人借阅/预约/罚款接口。
        </el-text>
      </el-card>
    </template>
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
  font-size: 24px;
  font-weight: 600;
  line-height: 1.3;
}

.stat__v small {
  font-size: 12px;
  font-weight: 400;
  margin-left: 2px;
  color: var(--el-text-color-secondary);
}

.primary {
  color: var(--el-color-primary);
}

.success {
  color: var(--el-color-success);
}

.warning {
  color: var(--el-color-warning);
}

.danger {
  color: var(--el-color-danger);
}

.block {
  margin-bottom: 14px;
}

.block__head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.muted {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.ml {
  margin-left: 6px;
}

.tip {
  display: block;
  margin-top: 10px;
}
</style>
