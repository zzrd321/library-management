<script setup lang="ts">
import { onMounted, ref, useSlots } from 'vue'
import { Loading } from '@element-plus/icons-vue'

import EmptyState from '@/components/EmptyState.vue'
import QueryForm from '@/components/QueryForm.vue'
import type {
  ProTableColumn,
  ProTableFetcher,
  ProTableQuery,
  QueryField,
  RowRecord,
} from '@/components/types'
import { DEFAULT_PAGE_SIZE, PAGE_SIZES } from '@/types/page'

/**
 * 分页表格：内置分页、加载态、错误态、空态、刷新与查询表单。
 *
 * 数据源只需要「当前页 + 总数」，因此可直接复用 B 的 Page<T>：
 *   const fetcher: ProTableFetcher = (p) => http.get('/readers', { params: p })
 * 列的具名插槽 = 列传 prop 名（如 #status），操作用统一的 #actions。
 */
const props = withDefaults(
  defineProps<{
    columns: ProTableColumn[]
    fetch: ProTableFetcher
    querySchema?: QueryField[]
    rowKey?: string
    defaultSize?: number
    immediate?: boolean
    selectable?: boolean
    emptyText?: string
  }>(),
  {
    querySchema: undefined,
    rowKey: 'id',
    defaultSize: DEFAULT_PAGE_SIZE,
    immediate: true,
    selectable: false,
    emptyText: '暂无数据',
  },
)

const emit = defineEmits<{ (e: 'loaded', total: number): void }>()

const slots = useSlots()
const rows = ref<RowRecord[]>([])
const total = ref(0)
const page = ref(1)
const size = ref(props.defaultSize)
const loading = ref(false)
const errorMessage = ref('')
const filters = ref<Record<string, unknown>>({})
const selected = ref<RowRecord[]>([])
const tableRef = ref<{ clearSelection: () => void } | null>(null)

function compactQuery(): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const [key, value] of Object.entries(filters.value)) {
    if (value === undefined || value === null || value === '') continue
    if (Array.isArray(value) && value.length === 0) continue
    out[key] = value
  }
  return out
}

async function load(): Promise<void> {
  loading.value = true
  errorMessage.value = ''
  try {
    const params: ProTableQuery = { page: page.value, size: size.value, ...compactQuery() }
    const result = await props.fetch(params)
    rows.value = [...result.items] as RowRecord[]
    total.value = Number(result.total) || 0
    emit('loaded', total.value)
  } catch (error) {
    // 具体错误文案已由 http 拦截器提示，这里保留错误态供页面内重试
    rows.value = []
    total.value = 0
    errorMessage.value = error instanceof Error ? error.message : '列表加载失败'
  } finally {
    loading.value = false
  }
}

function onSearch(query: Record<string, unknown>): void {
  filters.value = { ...query }
  page.value = 1
  void load()
}

function onReset(): void {
  filters.value = {}
  page.value = 1
  void load()
}

function onPageChange(next: number): void {
  page.value = next
  void load()
}

function onSizeChange(next: number): void {
  size.value = next
  page.value = 1
  void load()
}

function reload(): Promise<void> {
  page.value = 1
  return load()
}

function refresh(): Promise<void> {
  return load()
}

function clearSelection(): void {
  tableRef.value?.clearSelection()
}

function cellText(row: RowRecord, column: ProTableColumn, index: number): string {
  const value = row[column.prop]
  if (column.formatter) return column.formatter(row, value, index)
  return value === null || value === undefined || value === '' ? '—' : String(value)
}

function hasColumnSlot(column: ProTableColumn): boolean {
  return Boolean(slots[column.prop])
}

function onSelectionChange(value: RowRecord[]): void {
  selected.value = value
}

defineExpose({ reload, refresh, clearSelection, filters, page, size, selected })

onMounted(() => {
  if (props.immediate) void load()
})
</script>

<template>
  <div class="pro-table">
    <div v-if="querySchema?.length || $slots.toolbar" class="pro-table__head">
      <QueryForm
        v-if="querySchema?.length"
        :fields="querySchema"
        :query="filters"
        :loading="loading"
        @search="onSearch"
        @reset="onReset"
      />
      <div v-if="$slots.toolbar" class="pro-table__toolbar">
        <slot name="toolbar" />
      </div>
    </div>

    <el-alert
      v-if="errorMessage"
      class="pro-table__error"
      type="error"
      :closable="false"
      show-icon
    >
      <template #title>
        {{ errorMessage }}
        <el-button link type="primary" size="small" @click="refresh">重试</el-button>
      </template>
    </el-alert>

    <div class="pro-table__body">
      <el-table
        ref="tableRef"
        :data="rows"
        :row-key="rowKey"
        border
        stripe
        @selection-change="onSelectionChange"
      >
        <el-table-column v-if="selectable" type="selection" width="48" reserve-selection />
        <el-table-column
          v-for="column in columns"
          :key="column.prop"
          :prop="column.prop"
          :label="column.label"
          :width="column.width"
          :min-width="column.minWidth"
          :align="column.align ?? 'left'"
          :fixed="column.fixed"
          :sortable="column.sortable"
          :show-overflow-tooltip="column.showOverflowTooltip ?? true"
        >
          <template #default="scope">
            <slot
              v-if="hasColumnSlot(column)"
              :name="column.prop"
              :row="scope.row"
              :value="scope.row[column.prop]"
              :index="scope.$index"
            />
            <span v-else>{{ cellText(scope.row, column, scope.$index) }}</span>
          </template>
        </el-table-column>
        <el-table-column
          v-if="$slots.actions"
          label="操作"
          min-width="160"
          fixed="right"
          align="right"
        >
          <template #default="scope">
            <slot name="actions" :row="scope.row" :index="scope.$index" />
          </template>
        </el-table-column>

        <template #empty>
          <EmptyState :description="emptyText" />
        </template>
      </el-table>

      <div v-if="loading" class="pro-table__mask">
        <el-icon class="is-loading" :size="22"><Loading /></el-icon>
        <span>加载中…</span>
      </div>
    </div>

    <div class="pro-table__footer">
      <el-pagination
        :current-page="page"
        :page-size="size"
        :page-sizes="PAGE_SIZES"
        :total="total"
        background
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="onPageChange"
        @size-change="onSizeChange"
      />
    </div>
  </div>
</template>

<style scoped>
.pro-table__head {
  margin-bottom: 8px;
}

.pro-table__toolbar {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-bottom: 8px;
}

.pro-table__body {
  position: relative;
}

.pro-table__mask {
  position: absolute;
  inset: 0;
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  color: var(--app-text-secondary);
  background: rgb(255 255 255 / 65%);
  border-radius: var(--app-radius);
}

.pro-table__error {
  margin-bottom: 8px;
}

.pro-table__footer {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>
