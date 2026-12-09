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
import { issueCard } from '@/api/modules/cards'
import {
  createReader,
  deleteReader,
  getReader,
  listReaders,
  updateReader,
  type ReaderCategory,
  type ReaderDetail,
  type ReaderQuery,
  type ReaderUpdatePayload,
} from '@/api/modules/readers'
import {
  CARD_STATUS_WITH_NONE_OPTIONS,
  READER_CATEGORY_OPTIONS,
  readerCategoryLabel,
} from '@/constants/dict'
import { useAuthStore } from '@/stores/auth'
import { formatDate, formatMoney, formatText } from '@/utils/format'

/**
 * 读者管理（T33）。
 *
 * 数据源：`GET /readers`（分页 + keyword/分类/证状态/逾期/含已删除），
 * 详情：`GET /readers/{id}`（含借阅证与在借明细），编辑只改姓名/联系方式/年级/院系。
 * 约定：状态一律走 StatusTag；日期/金额走 utils/format；列表分页走 ProTable。
 */
const auth = useAuthStore()

interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)

const fetcher: ProTableFetcher = (params) => {
  const query: ReaderQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
    reader_category: (params.reader_category as ReaderCategory) || undefined,
    card_status: (params.card_status as ReaderQuery['card_status']) || undefined,
    has_overdue: params.has_overdue === 'true' ? true : undefined,
    include_deleted: params.include_deleted === 'true' ? true : undefined,
  }
  return listReaders(query)
}

const querySchema = computed<QueryField[]>(() => {
  const fields: QueryField[] = [
    { prop: 'keyword', label: '关键词', type: 'input', placeholder: '学号 / 姓名 / 联系方式', width: 220 },
    { prop: 'reader_category', label: '读者分类', type: 'select', options: READER_CATEGORY_OPTIONS },
    { prop: 'card_status', label: '借阅证', type: 'select', options: CARD_STATUS_WITH_NONE_OPTIONS },
    { prop: 'has_overdue', label: '逾期', type: 'select', options: [{ label: '仅看有逾期', value: 'true' }] },
  ]
  if (auth.isAdmin) {
    fields.push({
      prop: 'include_deleted',
      label: '逻辑删除',
      type: 'select',
      options: [{ label: '包含已删除', value: 'true' }],
    })
  }
  return fields
})

const columns: ProTableColumn[] = [
  { prop: 'reader_no', label: '读者号', width: 110 },
  { prop: 'name', label: '姓名', width: 90 },
  { prop: 'reader_category', label: '分类', width: 80 },
  { prop: 'grade', label: '年级 / 院系', minWidth: 110 },
  { prop: 'contact', label: '联系方式', minWidth: 150 },
  {
    prop: 'registered_at',
    label: '注册日期',
    width: 106,
    formatter: (_row, value) => formatDate(value as string),
  },
  { prop: 'card_no', label: '借阅证', minWidth: 185 },
  { prop: 'active_count', label: '在借 / 额度', width: 150, align: 'right' },
]

function onLoaded(value: number): void {
  total.value = value
}

/* ------------------------------ 新增 / 编辑 ------------------------------ */
const drawerOpen = ref(false)
const editingId = ref<number | null>(null)
const drawerModel = ref<RowRecord>({})
const submitting = ref(false)

const drawerTitle = computed(() => (editingId.value ? '编辑读者' : '新增读者'))

const formFields = computed<FormField[]>(() => [
  {
    prop: 'reader_no',
    label: '读者号',
    type: 'input',
    placeholder: '学号 / 工号，4–32 位字母或数字',
    disabled: editingId.value !== null,
  },
  { prop: 'name', label: '姓名', type: 'input', placeholder: '请输入姓名' },
  {
    prop: 'reader_category',
    label: '读者分类',
    type: 'select',
    options: READER_CATEGORY_OPTIONS,
    disabled: editingId.value !== null,
  },
  { prop: 'contact', label: '联系方式', type: 'input', placeholder: '邮箱 / 手机（可选）' },
  { prop: 'grade', label: '年级（学生）', type: 'input', placeholder: '如 2024级' },
  { prop: 'department', label: '院系（教师）', type: 'input', placeholder: '如 计算机学院' },
])

const formRules: FormRules = {
  reader_no: [
    { required: true, message: '请输入读者号', trigger: 'blur' },
    { pattern: /^[A-Za-z0-9]{4,32}$/, message: '4–32 位字母或数字', trigger: 'blur' },
  ],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  reader_category: [{ required: true, message: '请选择读者分类', trigger: 'change' }],
}

function openCreate(): void {
  editingId.value = null
  drawerModel.value = { reader_category: 'UNDERGRADUATE', grade: '', department: '' }
  drawerOpen.value = true
}

function openEdit(row: RowRecord): void {
  editingId.value = Number(row.reader_id)
  drawerModel.value = { ...row }
  drawerOpen.value = true
}

async function submitForm(payload: RowRecord): Promise<void> {
  const category = (payload.reader_category as ReaderCategory) ?? 'UNDERGRADUATE'
  const isTeacher = category === 'TEACHER'
  const grade = isTeacher ? null : String(payload.grade ?? '').trim() || null
  const department = isTeacher ? String(payload.department ?? '').trim() || null : null

  if (isTeacher && !department) {
    ElMessage.warning('教师读者请填写院系')
    return
  }
  if (!isTeacher && !grade) {
    ElMessage.warning('学生读者请填写年级')
    return
  }

  submitting.value = true
  try {
    if (editingId.value !== null) {
      const body: ReaderUpdatePayload = {
        name: String(payload.name ?? '').trim(),
        contact: String(payload.contact ?? '').trim() || null,
        grade,
        department,
      }
      await updateReader(editingId.value, body)
      ElMessage.success('已保存')
    } else {
      await createReader({
        reader_no: String(payload.reader_no ?? '').trim(),
        name: String(payload.name ?? '').trim(),
        reader_category: category,
        contact: String(payload.contact ?? '').trim() || null,
        grade,
        department,
      })
      ElMessage.success('读者已创建')
    }
    drawerOpen.value = false
    await tableRef.value?.refresh()
  } catch {
    // 409 DUPLICATE_KEY 等已由 http 拦截器提示，保留抽屉内容供用户修改
  } finally {
    submitting.value = false
  }
}

/* --------------------------------- 详情 ---------------------------------- */
const detailOpen = ref(false)
const detailLoading = ref(false)
const detail = ref<ReaderDetail | null>(null)

async function openDetail(row: RowRecord): Promise<void> {
  detailOpen.value = true
  detailLoading.value = true
  detail.value = null
  try {
    detail.value = await getReader(Number(row.reader_id))
  } catch {
    detailOpen.value = false
  } finally {
    detailLoading.value = false
  }
}

/* ------------------------------ 行内操作 -------------------------------- */
function hasValidCard(row: RowRecord): boolean {
  return Boolean(row.card_no) && row.card_status !== 'CANCELLED'
}

async function handleIssue(row: RowRecord): Promise<void> {
  await issueCard(Number(row.reader_id))
  await tableRef.value?.refresh()
}

async function handleDelete(): Promise<void> {
  if (!detail.value) return
  await deleteReader(detail.value.reader_id)
  detailOpen.value = false
  await tableRef.value?.refresh()
}
</script>

<template>
  <div class="page">
    <PageHeader title="读者管理" :subtitle="`共 ${total} 位读者 · 读者号为业务唯一键，重复返回 409`">
      <template #actions>
        <el-button type="primary" @click="openCreate">新增读者</el-button>
      </template>
    </PageHeader>

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="reader_id"
      empty-text="没有符合条件的读者"
      @loaded="onLoaded"
    >
      <template #reader_category="{ row }">
        {{ readerCategoryLabel(row.reader_category as string) }}
      </template>

      <template #grade="{ row }">
        {{ row.reader_category === 'TEACHER' ? formatText(row.department) : formatText(row.grade) }}
      </template>

      <template #card_no="{ row }">
        <template v-if="row.card_no">
          <span class="mono">{{ row.card_no }}</span>
          <StatusTag class="ml" domain="card_status" :value="row.card_status as string" />
        </template>
        <el-text v-else type="info" size="small">未办证</el-text>
      </template>

      <template #active_count="{ row }">
        <span class="num">{{ row.active_count }} / {{ row.max_books }}</span>
        <el-tag v-if="row.overdue_count" class="ml" type="danger" size="small">
          逾期 {{ row.max_overdue_days }} 天
        </el-tag>
      </template>

      <template #actions="{ row }">
        <el-button link type="primary" size="small" @click="openDetail(row)">详情</el-button>
        <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
        <el-tooltip
          :disabled="!hasValidCard(row)"
          :content="`该读者已持有效证 ${row.card_no}，如需换证请先注销或补办`"
          placement="top"
        >
          <span class="inline-block">
            <ConfirmButton
              :title="`确认为 ${row.name}（${row.reader_no}）办理借阅证？一人仅可持一张有效证`"
              text="办证"
              type="primary"
              success-message="借阅证已办理"
              :disabled="hasValidCard(row)"
              :on-confirm="() => handleIssue(row)"
            />
          </span>
        </el-tooltip>
      </template>
    </ProTable>

    <FormDrawer
      v-model="drawerOpen"
      :title="drawerTitle"
      :fields="formFields"
      :model="drawerModel"
      :rules="formRules"
      :submitting="submitting"
      width="520px"
      @submit="submitForm"
    />

    <el-drawer v-model="detailOpen" title="读者详情" size="560px">
      <div v-loading="detailLoading" class="detail">
        <template v-if="detail">
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="读者号">
              <span class="mono">{{ detail.reader_no }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="姓名">{{ detail.name }}</el-descriptions-item>
            <el-descriptions-item label="分类">
              {{ readerCategoryLabel(detail.reader_category) }}
            </el-descriptions-item>
            <el-descriptions-item label="年级 / 院系">
              {{ detail.reader_category === 'TEACHER' ? formatText(detail.department) : formatText(detail.grade) }}
            </el-descriptions-item>
            <el-descriptions-item label="联系方式">{{ formatText(detail.contact) }}</el-descriptions-item>
            <el-descriptions-item label="注册日期">{{ formatDate(detail.registered_at) }}</el-descriptions-item>
            <el-descriptions-item label="借阅证">
              <template v-if="detail.card">
                <span class="mono">{{ detail.card.card_no }}</span>
                <StatusTag class="ml" domain="card_status" :value="detail.card.status" />
              </template>
              <el-text v-else type="info" size="small">未办证</el-text>
            </el-descriptions-item>
            <el-descriptions-item label="额度">
              {{ detail.active_count }} / {{ detail.max_books }} 本（借期 {{ detail.loan_days }} 天）
            </el-descriptions-item>
            <el-descriptions-item label="逾期">
              <el-tag v-if="detail.overdue_count" type="danger" size="small">
                {{ detail.overdue_count }} 本，最长 {{ detail.max_overdue_days }} 天
              </el-tag>
              <span v-else>无</span>
            </el-descriptions-item>
            <el-descriptions-item label="未缴罚款">
              ¥{{ formatMoney(detail.unpaid_amount) }}
            </el-descriptions-item>
            <el-descriptions-item label="有效预约">
              {{ detail.active_reservations }} 个
            </el-descriptions-item>
            <el-descriptions-item label="逻辑删除">
              {{ detail.deleted ? '是' : '否' }}
            </el-descriptions-item>
          </el-descriptions>

          <h4 class="detail__title">在借明细（{{ detail.active_loans.length }}）</h4>
          <el-table :data="detail.active_loans" border size="small" empty-text="当前没有在借图书">
            <el-table-column prop="item_barcode" label="条码" width="110">
              <template #default="{ row }">
                <span class="mono">{{ row.item_barcode }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="title" label="书名" min-width="180" show-overflow-tooltip />
            <el-table-column prop="borrowed_at" label="借出" width="110">
              <template #default="{ row }">{{ formatDate(row.borrowed_at) }}</template>
            </el-table-column>
            <el-table-column prop="due_date" label="应还" width="110">
              <template #default="{ row }">{{ formatDate(row.due_date) }}</template>
            </el-table-column>
          </el-table>
        </template>
      </div>

      <template #footer>
        <div class="detail__foot">
          <ConfirmButton
            v-if="auth.isAdmin && detail"
            :title="`确认删除读者 ${detail.name}（${detail.reader_no}）？逻辑删除，默认列表不再显示，读者号可复用`"
            text="删除读者"
            type="danger"
            success-message="已删除（逻辑删除）"
            :disabled="detail.active_count > 0"
            :on-confirm="handleDelete"
          />
          <el-button @click="detailOpen = false">关闭</el-button>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.ml {
  margin-left: 6px;
}

.num {
  font-variant-numeric: tabular-nums;
}

.inline-block {
  display: inline-block;
}

.detail__title {
  margin: 20px 0 10px;
  font-size: 14px;
  font-weight: 600;
}

.detail__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}
</style>
