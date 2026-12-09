<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import EmptyState from '@/components/EmptyState.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusTag from '@/components/StatusTag.vue'
import { getTitle, listItems, listTitles, type ItemDetail, type TitleItem } from '@/api/modules/catalog'
import { createReservation } from '@/api/modules/reservations'
import { listReaders } from '@/api/modules/readers'
import { ITEM_TYPE_OPTIONS, itemTypeLabel } from '@/constants/dict'
import { useAuthStore } from '@/stores/auth'
import { formatText } from '@/utils/format'

/**
 * 馆藏检索（T34）：卡片网格 + 预约入口 + 馆藏抽屉。
 *
 * 预约规则（BR-008/011/Q6）：有可借副本时禁止预约；每人有效预约 ≤3；同一标题仅一条有效预约。
 * 读者本人预约不带 reader_id（后端取 token）；馆员/管理员代约需先按读者号定位。
 */
const auth = useAuthStore()

const keyword = ref('')
const itemType = ref('')
const onlyAvailable = ref(false)
const loading = ref(false)
const rows = ref<TitleItem[]>([])
const total = ref(0)
const page = ref(1)
const size = 24

async function load(): Promise<void> {
  loading.value = true
  try {
    const result = await listTitles({
      page: page.value,
      size,
      keyword: keyword.value.trim() || undefined,
      item_type: itemType.value || undefined,
    })
    rows.value = onlyAvailable.value
      ? result.items.filter((item) => item.available_count > 0)
      : result.items
    total.value = result.total
  } catch {
    rows.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function search(): void {
  page.value = 1
  void load()
}

function reset(): void {
  keyword.value = ''
  itemType.value = ''
  onlyAvailable.value = false
  search()
}

function onPageChange(value: number): void {
  page.value = value
  void load()
}

/* ------------------------------- 馆藏抽屉 -------------------------------- */
const itemsOpen = ref(false)
const itemsLoading = ref(false)
const items = ref<ItemDetail[]>([])
const activeTitle = ref<TitleItem | null>(null)

async function openItems(row: TitleItem): Promise<void> {
  activeTitle.value = row
  itemsOpen.value = true
  itemsLoading.value = true
  items.value = []
  try {
    const result = await listItems(row.title_id)
    items.value = result.items
  } catch {
    items.value = []
  } finally {
    itemsLoading.value = false
  }
}

async function showTitleDetail(row: TitleItem): Promise<void> {
  try {
    const detail = await getTitle(row.title_id)
    ElMessage.info(`${detail.title} · ${formatText(detail.authors)} · 预约 ${detail.reservation_count} 人`)
  } catch {
    // 404 已提示
  }
}

/* --------------------------------- 预约 ---------------------------------- */
const reserveOpen = ref(false)
const reserveReaderNo = ref('')
const reserveLoading = ref(false)
const reserveTarget = ref<TitleItem | null>(null)

async function reserve(row: TitleItem): Promise<void> {
  if (auth.isReader) {
    try {
      await ElMessageBox.confirm(
        `预约《${row.title}》？\n该书当前无可借副本，预约后进入 FIFO 队列。`,
        '确认预约',
        { confirmButtonText: '确认预约', cancelButtonText: '取消', type: 'info' },
      )
    } catch {
      return
    }
    try {
      const result = await createReservation({ title_id: row.title_id })
      ElMessage.success(`预约成功，排队第 ${result.queue_position ?? '—'} 位`)
    } catch {
      // 409 RESERVATION_NOT_ALLOWED 已提示
    }
    return
  }
  reserveTarget.value = row
  reserveReaderNo.value = ''
  reserveOpen.value = true
}

async function submitReserve(): Promise<void> {
  const readerNo = reserveReaderNo.value.trim()
  if (!readerNo || !reserveTarget.value) {
    ElMessage.warning('请输入读者号')
    return
  }
  reserveLoading.value = true
  try {
    const pageResult = await listReaders({ page: 1, size: 20, keyword: readerNo })
    const reader = pageResult.items.find((item) => item.reader_no === readerNo)
    if (!reader) {
      ElMessage.error(`未找到读者号 ${readerNo}`)
      return
    }
    const result = await createReservation({
      title_id: reserveTarget.value.title_id,
      reader_id: reader.reader_id,
    })
    ElMessage.success(`已为 ${reader.name} 预约，排队第 ${result.queue_position ?? '—'} 位`)
    reserveOpen.value = false
    await load()
  } catch {
    // 409 已提示
  } finally {
    reserveLoading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="馆藏检索" :subtitle="`共 ${total} 个书目 · 有可借副本时不能预约（BR-008）`" />

    <div class="filters">
      <el-input
        v-model="keyword"
        placeholder="书名 / 作者 / ISBN / 分类号"
        clearable
        style="max-width: 320px"
        @keyup.enter="search"
      />
      <el-select v-model="itemType" placeholder="全部类型" clearable style="width: 150px">
        <el-option v-for="opt in ITEM_TYPE_OPTIONS" :key="String(opt.value)" :label="opt.label" :value="opt.value" />
      </el-select>
      <el-checkbox v-model="onlyAvailable">只看可借</el-checkbox>
      <el-button type="primary" @click="search">查询</el-button>
      <el-button @click="reset">重置</el-button>
    </div>

    <div v-loading="loading">
      <el-row v-if="rows.length" :gutter="14">
        <el-col v-for="row in rows" :key="row.title_id" :xs="24" :sm="12" :lg="8" :xl="6">
          <el-card shadow="hover" class="book">
            <div class="book__head">
              <span class="book__title" :title="row.title">{{ row.title }}</span>
              <el-tag :type="row.available_count ? 'success' : 'info'" size="small">
                {{ row.available_count ? '可借' : '暂无可借' }}
              </el-tag>
            </div>
            <div class="book__meta">{{ formatText(row.authors) }}</div>
            <div class="book__meta muted">
              {{ formatText(row.publisher) }} · {{ formatText(row.category_code) }} · {{ itemTypeLabel(row.item_type) }}
            </div>
            <div class="book__foot">
              <span class="avail" :class="{ zero: !row.available_count }">
                可借 <b>{{ row.available_count }}</b> / 共 {{ row.item_count }}
              </span>
              <div class="book__acts">
                <el-button link type="primary" size="small" @click="showTitleDetail(row)">详情</el-button>
                <el-button link type="primary" size="small" @click="openItems(row)">馆藏</el-button>
                <el-tooltip
                  :content="row.available_count > 0 ? '有可借副本，无需预约（BR-008）' : '预约该书，进入 FIFO 队列'"
                  placement="top"
                >
                  <span class="reserve-wrap">
                    <el-button
                      size="small"
                      type="primary"
                      :disabled="row.available_count > 0"
                      @click="reserve(row)"
                    >
                      预约
                    </el-button>
                  </span>
                </el-tooltip>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <EmptyState v-else description="没有匹配的图书，换个关键词试试" />
    </div>

    <div v-if="total > size" class="pager">
      <el-pagination
        :current-page="page"
        :page-size="size"
        :total="total"
        background
        layout="prev, pager, next, total"
        @current-change="onPageChange"
      />
    </div>

    <el-drawer v-model="itemsOpen" :title="`馆藏 · ${activeTitle?.title ?? ''}`" size="760px">
      <div v-loading="itemsLoading">
        <el-table :data="items" border size="small" empty-text="该标题下暂无副本">
          <el-table-column prop="barcode" label="条码" width="130">
            <template #default="{ row }">
              <span class="mono">{{ row.barcode }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <StatusTag domain="item_status" :value="row.status" />
            </template>
          </el-table-column>
          <el-table-column prop="location" label="馆藏位置" min-width="130">
            <template #default="{ row }">{{ formatText(row.location) }}</template>
          </el-table-column>
          <el-table-column label="版次 / 期号" width="120">
            <template #default="{ row }">{{ formatText(row.edition || row.issue_no) }}</template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <el-dialog v-model="reserveOpen" title="代读者预约" width="440px">
      <el-form label-width="72px" @submit.prevent="submitReserve">
        <el-form-item label="读者号">
          <el-input v-model="reserveReaderNo" placeholder="如 2024002" clearable @keyup.enter="submitReserve" />
        </el-form-item>
        <el-text type="info" size="small">
          预约《{{ reserveTarget?.title }}》；读者须持有效证且该标题当前无可借副本。
        </el-text>
      </el-form>
      <template #footer>
        <el-button @click="reserveOpen = false">取消</el-button>
        <el-button type="primary" :loading="reserveLoading" @click="submitReserve">确认预约</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.filters {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 14px;
  flex-wrap: wrap;
}

.book {
  margin-bottom: 14px;
  height: calc(100% - 14px);
}

.book__head {
  display: flex;
  gap: 8px;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 6px;
}

.book__title {
  font-weight: 600;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.book__meta {
  font-size: 12.5px;
  color: var(--el-text-color-regular);
  margin-bottom: 2px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.muted {
  color: var(--el-text-color-secondary);
}

.book__foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed var(--el-border-color-lighter);
}

.avail b {
  color: var(--el-color-success);
}

.avail.zero b {
  color: var(--el-color-danger);
}

.book__acts {
  display: flex;
  align-items: center;
  gap: 2px;
}

.reserve-wrap {
  display: inline-block;
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
</style>
