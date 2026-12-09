<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { FormRules } from 'element-plus'

import ConfirmButton from '@/components/ConfirmButton.vue'
import FormDrawer from '@/components/FormDrawer.vue'
import PageHeader from '@/components/PageHeader.vue'
import ProTable from '@/components/ProTable.vue'
import type { FormField, ProTableColumn, ProTableFetcher, QueryField, RowRecord } from '@/components/types'
import { createAdmin, deleteAdmin, listAdmins, type AdminItem, type AdminQuery } from '@/api/modules/admins'
import { roleLabelOf, type Role } from '@/constants/role'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/utils/format'

/**
 * 管理员管理（T37，仅管理员）。
 *
 * 仅能新建图书管理员（角色由后端固定 LIBRARIAN）；删除为逻辑删除；
 * 不能删除当前登录账号（后端 409 CANNOT_DELETE_SELF，前端先禁用）。
 */
const auth = useAuthStore()

interface TableExposed {
  refresh: () => Promise<void>
  reload: () => Promise<void>
}

const tableRef = ref<TableExposed | null>(null)
const total = ref(0)

const fetcher: ProTableFetcher = (params) => {
  const query: AdminQuery = {
    page: params.page,
    size: params.size,
    keyword: (params.keyword as string) || undefined,
  }
  return listAdmins(query)
}

const querySchema: QueryField[] = [
  { prop: 'keyword', label: '关键词', type: 'input', placeholder: '工号 / 姓名', width: 220 },
]

const columns: ProTableColumn[] = [
  { prop: 'staff_no', label: '工号', width: 140 },
  { prop: 'name', label: '姓名', width: 140 },
  { prop: 'role_label', label: '角色', width: 140 },
  { prop: 'created_at', label: '创建时间', width: 170 },
]

function onLoaded(value: number): void {
  total.value = value
}

const drawerOpen = ref(false)
const submitting = ref(false)
const model = ref<RowRecord>({ role: 'LIBRARIAN' })

const fields = computed<FormField[]>(() => [
  { prop: 'staff_no', label: '工号', type: 'input', placeholder: '如 L0003' },
  { prop: 'name', label: '姓名', type: 'input', placeholder: '如 张馆员' },
  { prop: 'password', label: '初始密码', type: 'input', placeholder: '≥6 位，bcrypt 入库' },
  {
    prop: 'role',
    label: '角色',
    type: 'select',
    options: [{ label: '图书管理员', value: 'LIBRARIAN' }],
    disabled: true,
  },
])

const rules: FormRules = {
  staff_no: [{ required: true, message: '请输入工号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入初始密码', trigger: 'blur' },
    { min: 6, max: 128, message: '密码长度 6–128 位', trigger: 'blur' },
  ],
}

function openCreate(): void {
  model.value = { role: 'LIBRARIAN' }
  drawerOpen.value = true
}

async function submit(payload: RowRecord): Promise<void> {
  submitting.value = true
  try {
    await createAdmin({
      staff_no: String(payload.staff_no ?? '').trim(),
      name: String(payload.name ?? '').trim(),
      password: String(payload.password ?? ''),
      role: 'LIBRARIAN',
    })
    ElMessage.success('账号已创建')
    drawerOpen.value = false
    await tableRef.value?.refresh()
  } catch {
    // 409 DUPLICATE_KEY 已提示
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row: RowRecord): Promise<void> {
  const admin = row as unknown as AdminItem
  await deleteAdmin(admin.admin_id)
  await tableRef.value?.refresh()
}

function isSelf(row: RowRecord): boolean {
  // 用工号比对（admin_id 与登录 id 分属不同表，直接比 id 会误判）
  return Boolean(auth.user?.staffNo) && row.staff_no === auth.user?.staffNo
}
</script>

<template>
  <div class="page">
    <PageHeader title="管理员管理" :subtitle="`共 ${total} 个账号 · 仅可新建图书管理员，删除为逻辑删除`">
      <template #actions>
        <el-button type="primary" @click="openCreate">新增账号</el-button>
      </template>
    </PageHeader>

    <ProTable
      ref="tableRef"
      :columns="columns"
      :fetch="fetcher"
      :query-schema="querySchema"
      row-key="admin_id"
      empty-text="没有管理员账号"
      @loaded="onLoaded"
    >
      <template #staff_no="{ row }">
        <span class="mono">{{ row.staff_no }}</span>
      </template>

      <template #role_label="{ row }">
        <el-tag :type="row.role === 'SYSTEM_ADMIN' ? 'primary' : 'info'" size="small">
          {{ roleLabelOf(String(row.role ?? '').toLowerCase() as Role) }}
        </el-tag>
      </template>

      <template #created_at="{ row }">{{ formatDateTime(row.created_at) }}</template>

      <template #actions="{ row }">
        <ConfirmButton
          :title="`确认删除账号 ${row.name}（${row.staff_no}）？逻辑删除，历史经办记录保留`"
          text="删除"
          type="danger"
          success-message="已删除（逻辑删除）"
          :disabled="isSelf(row)"
          :on-confirm="() => handleDelete(row)"
        />
        <el-text v-if="isSelf(row)" type="info" size="small" class="self">当前账号</el-text>
      </template>
    </ProTable>

    <FormDrawer
      v-model="drawerOpen"
      title="新增管理员账号"
      :fields="fields"
      :model="model"
      :rules="rules"
      :submitting="submitting"
      width="480px"
      @submit="submit"
    />
  </div>
</template>

<style scoped>
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.self {
  margin-left: 6px;
}
</style>
