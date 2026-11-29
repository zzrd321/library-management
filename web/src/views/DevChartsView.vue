<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import ChartCard from '@/components/ChartCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import {
  fetchCategories,
  fetchTopBooks,
  fetchTrend,
  type CategoryStat,
  type TopBook,
  type TrendPoint,
} from '@/api/modules/stats'
import {
  buildCategoryPieOption,
  buildTopBooksOption,
  buildTrendOption,
} from '@/utils/charts'

/**
 * 图表组件演示（C 的 T32 支援）：用真实 /stats/* 数据渲染三张图。
 * D 的仪表盘（T32）可以直接复用 ChartCard + build*Option，仅需替换数据源与卡片布局。
 * 注意：READER 访问统计接口是 403，所以本页限定馆员/管理员。
 */
const trendDays = ref(30)
const trend = ref<TrendPoint[]>([])
const categories = ref<CategoryStat[]>([])
const topBooks = ref<TopBook[]>([])

const loadingTrend = ref(false)
const loadingCategories = ref(false)
const loadingTopBooks = ref(false)
const errorMessage = ref('')

const trendOption = computed(() => buildTrendOption(trend.value))
const categoryOption = computed(() => buildCategoryPieOption(categories.value))
const topBooksOption = computed(() => buildTopBooksOption(topBooks.value))

async function loadTrend(): Promise<void> {
  loadingTrend.value = true
  try {
    trend.value = await fetchTrend(trendDays.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '趋势数据加载失败'
  } finally {
    loadingTrend.value = false
  }
}

async function loadCategories(): Promise<void> {
  loadingCategories.value = true
  try {
    categories.value = await fetchCategories()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '分类数据加载失败'
  } finally {
    loadingCategories.value = false
  }
}

async function loadTopBooks(): Promise<void> {
  loadingTopBooks.value = true
  try {
    topBooks.value = await fetchTopBooks(10)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'TOP10 数据加载失败'
  } finally {
    loadingTopBooks.value = false
  }
}

async function refreshAll(): Promise<void> {
  errorMessage.value = ''
  await Promise.all([loadTrend(), loadCategories(), loadTopBooks()])
}

function onDaysChange(): void {
  void loadTrend()
}

onMounted(refreshAll)
</script>

<template>
  <div class="page">
    <PageHeader title="图表组件演示（T32 支援）" subtitle="真实数据来自 GET /api/v1/stats/*；D 的仪表盘可直接复用 ChartCard 与 build*Option">
      <template #actions>
        <el-button :loading="loadingTrend || loadingCategories || loadingTopBooks" @click="refreshAll">
          刷新数据
        </el-button>
      </template>
    </PageHeader>

    <el-alert
      v-if="errorMessage"
      class="charts__error"
      type="error"
      :closable="false"
      show-icon
      :title="errorMessage"
      description="统计接口仅对馆员/管理员开放（READER 为 403）；若提示登录失效请重新登录。"
    />

    <el-row :gutter="16">
      <el-col :xs="24" :lg="24">
        <el-card shadow="never" class="charts__card">
          <template #header>
            <div class="charts__header">
              <span>借还趋势（近 {{ trendDays }} 天）</span>
              <el-radio-group v-model="trendDays" size="small" @change="onDaysChange">
                <el-radio-button :value="7">7 天</el-radio-button>
                <el-radio-button :value="30">30 天</el-radio-button>
                <el-radio-button :value="90">90 天</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <ChartCard
            :option="trendOption"
            :height="320"
            :loading="loadingTrend"
            :empty="!loadingTrend && trend.length === 0"
            empty-text="近段时间没有借还记录"
          />
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card shadow="never" class="charts__card">
          <template #header><span>分类借阅占比</span></template>
          <ChartCard
            :option="categoryOption"
            :height="320"
            :loading="loadingCategories"
            :empty="!loadingCategories && categories.length === 0"
            empty-text="暂无分类借阅数据"
          />
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card shadow="never" class="charts__card">
          <template #header><span>热门图书 TOP10</span></template>
          <ChartCard
            :option="topBooksOption"
            :height="320"
            :loading="loadingTopBooks"
            :empty="!loadingTopBooks && topBooks.length === 0"
            empty-text="暂无借阅排行"
          />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.charts__card {
  margin-bottom: 16px;
}

.charts__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.charts__error {
  margin-bottom: 16px;
}
</style>
