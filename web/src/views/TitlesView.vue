<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { FormRules } from 'element-plus'

import ConfirmButton from '@/components/ConfirmButton.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProTable from '@/components/ProTable.vue'
import StatusTag from '@/components/StatusTag.vue'
import type {
  FormField,
  ProTableColumn,
  ProTableFetcher,
  QueryField,
  RowRecord,
} from '@/components/types'
import {
  addItem,
  createTitle,
  deleteItem,
  deleteTitle,
  listItems,
  listTitles,
  updateTitle,
  type ItemDetail,
  type ItemPayload,
  type TitleItem,
  type TitleQuery,
  type TitlePayload,
} from '@/api/modules/catalog'
import { ITEM_TYPE_OPTIONS, itemTypeLabel } from '@/constants/dict'
import { formatText } from '@/utils/format'

/**
 * 图书编目（T34）：标题列表 + 副本抽屉（主从）。
 *
 * - 标题：新增/编辑/删除；`item_type` 决定罚款规则取值，编辑时锁定不可改；
 * - 副本：按标题查看清单、新增、剔旧；在借/预约保留的副本剔旧会被后端 409 拒绝。
 * - 有副本的标题不允许删除（后端 409 TITLE_HAS_ITEMS），前端直接禁用并说明。
 */
interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)

const fetcher: ProTableFetcher = (params) => {
  const query: TitleQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
    item_type: (params.item_type as string) || undefined,
  }
  return listTitles(query)
}

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '书名 / 作者 / ISBN', width: 230 },
  { prop: 'item_type', label: '载体类型', type: 'select', options: ITEM_TYPE_OPTIONS },
]

const columns: ProTableColumn[] = [
  { prop: 'title', label: '书名', minWidth: 220 },
  { prop: 'authors', label: '作者', minWidth: 150 },
  { prop: 'isbn', label: 'ISBN', width: 140 },
  { prop: 'publisher', label: '出版社', minWidth: 150 },
  { prop: 'item_type', label: '类型', width: 100 },
  { prop: 'item_count', label: '副本 / 可借', width: 120, align: 'right' },
]

function onLoaded(value: number): void {
  total.value = value
}

/* ------------------------------ 标题新增 / 编辑 ------------------------------ */
const titleDrawerOpen = ref(false)
const editingTitleId = ref<number | null>(null)
const titleModel = ref<RowRecord>({})
const submitting = ref(false)

const titleDrawerTitle = computed(() => (editingTitleId.value ? '编辑标题' : '新增标题'))

const titleFields = computed<FormField[]>(() => [
  { prop: 'title', label: '书名', type: 'input', placeholder: '书名 / 题名' },
  { prop: 'authors', label: '作者', type: 'input', placeholder: '多作者用逗号分隔' },
  { prop: 'isbn', label: 'ISBN', type: 'input', placeholder: '可空（期刊/论文）' },
  { prop: 'publisher', label: '出版社', type: 'input', placeholder: '可空' },
  { prop: 'category_code', label: '分类号', type: 'input', placeholder: '如 TP311.13' },
  {
    prop: 'item_type',
    label: '载体类型',
    type: 'select',
    options: ITEM_TYPE_OPTIONS,
    disabled: editingTitleId.value !== null,
  },
])

const titleRules: FormRules = {
  title: [{ required: true, message: '请输入书名', trigger: 'blur' }],
  item_type: [{ required: true, message: '请选择载体类型', trigger: 'change' }],
}

function openCreateTitle(): void {
  editingTitleId.value = null
  titleModel.value = { item_type: 'CHINESE_BOOK' }
  titleDrawerOpen.value = true
}

function openEditTitle(row: RowRecord): void {
  editingTitleId.value = Number(row.title_id)
  titleModel.value = { ...row }
  titleDrawerOpen.value = true
}

async function submitTitle(payload: RowRecord): Promise<void> {
  const body: TitlePayload = {
    title: String(payload.title ?? '').trim(),
    authors: String(payload.authors ?? '').trim() || null,
    isbn: String(payload.isbn ?? '').trim() || null,
    publisher: String(payload.publisher ?? '').trim() || null,
    category_code: String(payload.category_code ?? '').trim() || null,
    item_type: String(payload.item_type ?? 'CHINESE_BOOK'),
  }
  submitting.value = true
  try {
    if (editingTitleId.value !== null) {
      await updateTitle(editingTitleId.value, {
        title: body.title,
        authors: body.authors,
        isbn: body.isbn,
        publisher: body.publisher,
        category_code: body.category_code,
      })
      ElMessage.success('已保存')
    } else {
      await createTitle(body)
      ElMessage.success('标题已创建')
    }
    titleDrawerOpen.value = false
    await tableRef.value?.refresh()
  } catch {
    // 400/409 已由拦截器提示
  } finally {
    submitting.value = false
  }
}

async function handleDeleteTitle(row: RowRecord): Promise<void> {
  await deleteTitle(Number(row.title_id))
  await tableRef.value?.refresh()
}

/* --------------------------------- 副本抽屉 -------------------------------- */
const itemsDrawerOpen = ref(false)
const itemsLoading = ref(false)
const currentTitle = ref<TitleItem | null>(null)
const items = ref<ItemDetail[]>([])

async function openItems(row: RowRecord): Promise<void> {
  currentTitle.value = row as unknown as TitleItem
  itemsDrawerOpen.value = true
  await loadItems()
}

async function loadItems(): Promise<void> {
  if (!currentTitle.value) return
  itemsLoading.value = true
  try {
    const result = await listItems(currentTitle.value.title_id)
    items.value = result.items
  } catch {
    items.value = []
  } finally {
    itemsLoading.value = false
  }
}

const itemDrawerOpen = ref(false)
const itemModel = ref<RowRecord>({})

const itemFields = computed<FormField[]>(() => {
  const type = currentTitle.value?.item_type ?? 'CHINESE_BOOK'
  const isBook = type.endsWith('BOOK')
  const isMagazine = type.endsWith('MAGAZINE')
  const fields: FormField[] = [
    { prop: 'barcode', label: '条码', type: 'input', placeholder: '全局唯一，如 B202600101' },
    { prop: 'location', label: '馆藏位置', type: 'input', placeholder: '如 B区2排2架' },
    { prop: 'language', label: '语种', type: 'select', options: [{ label: '中文', value: 'CHINESE' }, { label: '外文', value: 'FOREIGN' }] },
  ]
  if (isBook) fields.push({ prop: 'edition', label: '版次', type: 'input', placeholder: '如 第2版' })
  if (isMagazine) fields.push({ prop: 'issue_no', label: '期号', type: 'input', placeholder: '如 2026-11' })
  if (type === 'THESIS') {
    fields.push(
      { prop: 'advisor', label: '导师', type: 'input' },
      { prop: 'awarding_unit', label: '授予单位', type: 'input' },
      { prop: 'degree', label: '学位', type: 'input' },
    )
  }
  return fields
})

const itemRules: FormRules = {
  barcode: [{ required: true, message: '请输入条码', trigger: 'blur' }],
  location: [{ required: true, message: '请输入馆藏位置', trigger: 'blur' }],
}

function openAddItem(): void {
  itemModel.value = { language: 'CHINESE' }
  itemDrawerOpen.value = true
}

async function submitItem(payload: RowRecord): Promise<void> {
  if (!currentTitle.value) return
  const body: ItemPayload = {
    barcode: String(payload.barcode ?? '').trim(),
    location: String(payload.location ?? '').trim(),
    item_type: currentTitle.value.item_type,
    language: (payload.language as string) || null,
    edition: String(payload.edition ?? '').trim() || null,
    issue_no: String(payload.issue_no ?? '').trim() || null,
    advisor: String(payload.advisor ?? '').trim() || null,
    awarding_unit: String(payload.awarding_unit ?? '').trim() || null,
    degree: String(payload.degree ?? '').trim() || null,
  }
  submitting.value = true
  try {
    await addItem(currentTitle.value.title_id, body)
    ElMessage.success('副本已创建')
    itemDrawerOpen.value = false
    await loadItems()
    await tableRef.value?.refresh()
  } catch {
    // 409 DUPLICATE_KEY 等已提示
  } finally {
    submitting.value = false
  }
}

async function handleDeleteItem(row: unknown): Promise<void> {
  const item = row as ItemDetail
  await deleteItem(item.item_id)
  await loadItems()
  await tableRef.value?.refresh()
}
</script>

<template>
  <div class="page">
    <PageHeader title="图书编目" :subtitle="`共 ${total} 个书目 · 有副本的标题不可删除`">
      <template #actions>
        <el-button type="primary" @click="openCreateTitle">新增标题</el-button>
      </template>
    </PageHeader>

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="title_id"
      empty-text="没有符合条件的书目"
      @loaded="onLoaded"
    >
      <template #title="{ row }">
        <el-button link type="primary" @click="openItems(row)">{{ row.title }}</el-button>
      </template>

      <template #authors="{ row }">{{ formatText(row.authors) }}</template>
      <template #isbn="{ row }">
        <span class="mono">{{ formatText(row.isbn) }}</span>
      </template>
      <template #publisher="{ row }">{{ formatText(row.publisher) }}</template>
      <template #item_type="{ row }">{{ itemTypeLabel(row.item_type) }}</template>

      <template #item_count="{ row }">
        {{ row.item_count }} /
        <b :class="row.available_count ? 'ok' : 'zero'">{{ row.available_count }}</b>
      </template>

      <template #actions="{ row }">
        <el-button link type="primary" size="small" @click="openItems(row)">副本</el-button>
        <el-button link type="primary" size="small" @click="openEditTitle(row)">编辑</el-button>
        <el-tooltip
          :disabled="row.item_count === 0"
          :content="`该标题下还有 ${row.item_count} 个副本，请先剔除全部副本`"
          placement="top"
        >
          <span class="inline-block">
            <ConfirmButton
              :title="`确认删除《${row.title}》？逻辑删除，默认列表不再显示`"
              text="删除"
              type="danger"
              success-message="已删除（逻辑删除）"
              :disabled="row.item_count > 0"
              :on-confirm="() => handleDeleteTitle(row)"
            />
          </span>
        </el-tooltip>
      </template>
    </ProTable>

    <FormDrawer
      v-model="titleDrawerOpen"
      :title="titleDrawerTitle"
      :fields="titleFields"
      :model="titleModel"
      :rules="titleRules"
      :submitting="submitting"
      width="520px"
      @submit="submitTitle"
    />

    <!-- 副本抽屉 -->
    <el-drawer v-model="itemsDrawerOpen" :title="`副本管理 · ${currentTitle?.title ?? ''}`" size="820px">
      <div v-loading="itemsLoading">
        <div class="items-head">
          <el-text type="info" size="small">
            类型：{{ itemTypeLabel(currentTitle?.item_type) }} · 副本 {{ currentTitle?.item_count }} 个 ·
            可借 {{ currentTitle?.available_count }} 个
          </el-text>
          <el-button type="primary" @click="openAddItem">新增副本</el-button>
        </div>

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
          <el-table-column prop="location" label="位置" min-width="130">
            <template #default="{ row }">{{ formatText(row.location) }}</template>
          </el-table-column>
          <el-table-column label="语种" width="80">
            <template #default="{ row }">
              {{ row.language === 'FOREIGN' ? '外文' : row.language === 'CHINESE' ? '中文' : '—' }}
            </template>
          </el-table-column>
          <el-table-column label="版次 / 期号" min-width="110">
            <template #default="{ row }">{{ formatText(row.edition || row.issue_no) }}</template>
          </el-table-column>
          <el-table-column label="论文信息" min-width="150">
            <template #default="{ row }">
              <template v-if="row.item_type === 'THESIS'">
                {{ formatText(row.advisor) }} / {{ formatText(row.awarding_unit) }} / {{ formatText(row.degree) }}
              </template>
              <span v-else>—</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="90" align="right">
            <template #default="{ row }">
              <ConfirmButton
                :title="`确认剔除副本 ${row.barcode}？逻辑删除，条码可复用`"
                text="剔旧"
                type="danger"
                success-message="已剔旧"
                :disabled="row.status !== 'AVAILABLE'"
                :on-confirm="() => handleDeleteItem(row)"
              />
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <FormDrawer
      v-model="itemDrawerOpen"
      title="新增副本"
      :fields="itemFields"
      :model="itemModel"
      :rules="itemRules"
      :submitting="submitting"
      width="480px"
      @submit="submitItem"
    />
  </div>
</template>

<style scoped>
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.inline-block {
  display: inline-block;
}

.ok {
  color: var(--el-color-success);
}

.zero {
  color: var(--el-color-danger);
}

.items-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
</style>
