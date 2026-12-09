<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import PageHeader from '@/components/PageHeader.vue'
import {
  getBorrowPolicies,
  getFineRules,
  saveBorrowPolicy,
  saveFineRule,
  type BorrowPolicy,
  type FineRule,
} from '@/api/modules/policies'
import { READER_CATEGORY_LABEL, readerCategoryLabel, itemTypeLabel } from '@/constants/dict'
import { formatDateTime, formatMoney } from '@/utils/format'

/**
 * 规则配置（T37，仅管理员）。
 *
 * 两个 Tab：借阅规则（5 类读者 × 上限/期限）、罚款规则（5 类载体 × 日单价/封顶）。
 * 行内编辑 + 单行保存；保存后提示「仅对未来借阅生效」（Q11），历史罚款保留快照。
 */
const tab = ref<'borrow' | 'fine'>('borrow')
const loading = ref(false)
const savingKey = ref('')
const borrowPolicies = ref<BorrowPolicy[]>([])
const fineRules = ref<FineRule[]>([])

const borrowRows = computed(() => borrowPolicies.value)
const fineRows = computed(() => fineRules.value)

async function load(): Promise<void> {
  loading.value = true
  try {
    const [borrow, fine] = await Promise.all([getBorrowPolicies(), getFineRules()])
    borrowPolicies.value = borrow.map((row) => ({ ...row }))
    fineRules.value = fine.map((row) => ({ ...row }))
  } catch {
    // 403/网络错误已提示
  } finally {
    loading.value = false
  }
}

async function saveBorrow(raw: unknown): Promise<void> {
  const row = raw as BorrowPolicy
  if (row.max_books < 1 || row.loan_days < 1) {
    ElMessage.warning('借阅上限与期限必须为正整数')
    return
  }
  savingKey.value = `borrow:${row.category}`
  try {
    const saved = await saveBorrowPolicy(row)
    Object.assign(row, saved)
    ElMessage.success('已保存，仅对新借阅生效')
  } catch {
    // 400 已提示
  } finally {
    savingKey.value = ''
  }
}

async function saveFine(raw: unknown): Promise<void> {
  const row = raw as FineRule
  if (row.daily_rate < 0 || row.cap < 0) {
    ElMessage.warning('金额不能为负')
    return
  }
  savingKey.value = `fine:${row.item_type}`
  try {
    const saved = await saveFineRule(row)
    Object.assign(row, saved)
    ElMessage.success('已保存，仅对新增罚款生效')
  } catch {
    // 400 已提示
  } finally {
    savingKey.value = ''
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader
      title="规则配置"
      subtitle="借阅规则按读者分类、罚款规则按载体类型维护；修改仅对未来生效（Q11）"
    >
      <template #actions>
        <el-button :loading="loading" @click="load">刷新</el-button>
      </template>
    </PageHeader>

    <el-tabs v-model="tab">
      <el-tab-pane label="借阅规则" name="borrow">
        <el-card v-loading="loading" shadow="never">
          <el-table :data="borrowRows" border size="small" empty-text="规则未配置">
            <el-table-column label="读者分类" min-width="160">
              <template #default="{ row }">
                {{ readerCategoryLabel(row.category) }}
                <span class="muted mono">{{ row.category }}</span>
              </template>
            </el-table-column>
            <el-table-column label="借阅上限（册）" width="160">
              <template #default="{ row }">
                <el-input-number v-model="row.max_books" :min="1" :max="50" size="small" controls-position="right" />
              </template>
            </el-table-column>
            <el-table-column label="借阅期限（天）" width="160">
              <template #default="{ row }">
                <el-input-number v-model="row.loan_days" :min="1" :max="365" size="small" controls-position="right" />
              </template>
            </el-table-column>
            <el-table-column label="最后更新" min-width="150">
              <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="90" align="right">
              <template #default="{ row }">
                <el-button
                  link
                  type="primary"
                  size="small"
                  :loading="savingKey === `borrow:${row.category}`"
                  @click="saveBorrow(row)"
                >
                  保存
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-text type="info" size="small" class="tip">
            共 {{ Object.keys(READER_CATEGORY_LABEL).length }} 类读者；上限/期限为 0 会被后端拒绝（400）。
          </el-text>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="罚款规则" name="fine">
        <el-card v-loading="loading" shadow="never">
          <el-table :data="fineRows" border size="small" empty-text="规则未配置">
            <el-table-column label="载体类型" min-width="160">
              <template #default="{ row }">
                {{ itemTypeLabel(row.item_type) }}
                <span class="muted mono">{{ row.item_type }}</span>
              </template>
            </el-table-column>
            <el-table-column label="日罚金（元/天）" width="170">
              <template #default="{ row }">
                <el-input-number
                  v-model="row.daily_rate"
                  :min="0"
                  :max="100"
                  :precision="2"
                  :step="0.1"
                  size="small"
                  controls-position="right"
                />
              </template>
            </el-table-column>
            <el-table-column label="单笔封顶（元）" width="170">
              <template #default="{ row }">
                <el-input-number
                  v-model="row.cap"
                  :min="0"
                  :max="10000"
                  :precision="2"
                  :step="1"
                  size="small"
                  controls-position="right"
                />
              </template>
            </el-table-column>
            <el-table-column label="最后更新" min-width="150">
              <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="90" align="right">
              <template #default="{ row }">
                <el-button
                  link
                  type="primary"
                  size="small"
                  :loading="savingKey === `fine:${row.item_type}`"
                  @click="saveFine(row)"
                >
                  保存
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-text type="info" size="small" class="tip">
            金额以「元」提交，后端换算为分存储（BR-017）；封顶默认 ¥50.00（BR-004）。
            当前示例：中文图书 ¥{{ formatMoney(fineRows[0]?.daily_rate ?? 0) }}/天。
          </el-text>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.muted {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  margin-left: 6px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.tip {
  display: block;
  margin-top: 12px;
}
</style>
