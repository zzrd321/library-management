<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'

import PageHeader from '@/components/PageHeader.vue'
import {
  downloadTemplate,
  exportCsv,
  importCsv,
  listImportLogs,
  type ExportKind,
  type ImportLogItem,
  type ImportTarget,
} from '@/api/modules/imports'
import { formatDateTime } from '@/utils/format'

/**
 * 系统工具（T38，仅管理员）。
 *
 * ① CSV 导入（模板下载 + 上传 + 逐行错误报告）；② 导入历史；③ 数据导出；
 * ④ SQL 演示的说明入口（真实 SQL 见 `db/mysql/09_demo_queries.sql` 与 A 的 T28）。
 */
const tab = ref<'import' | 'logs' | 'export'>('import')

const target = ref<ImportTarget>('readers')
const file = ref<File | null>(null)
const uploading = ref(false)
const result = ref<ImportLogItem | null>(null)

const logs = ref<ImportLogItem[]>([])
const logTotal = ref(0)
const logPage = ref(1)
const logSize = 20
const logsLoading = ref(false)

const exporting = ref<ExportKind | ''>('')

function onFileChange(upload: UploadFile): void {
  file.value = upload.raw ?? null
  if (file.value && !file.value.name.toLowerCase().endsWith('.csv')) {
    ElMessage.warning('仅支持 .csv 文件')
    file.value = null
  }
}

async function handleTemplate(): Promise<void> {
  await downloadTemplate(target.value)
  ElMessage.success('模板已开始下载')
}

async function handleImport(): Promise<void> {
  if (!file.value) {
    ElMessage.warning('请先选择 CSV 文件')
    return
  }
  uploading.value = true
  result.value = null
  try {
    result.value = await importCsv(target.value, file.value)
    if (result.value.failed_rows > 0) {
      ElMessage.warning(`导入完成：成功 ${result.value.success_rows} 行，失败 ${result.value.failed_rows} 行`)
    } else {
      ElMessage.success(`导入成功：共 ${result.value.total_rows} 行`)
    }
    await loadLogs()
  } catch {
    // 400/403 已由拦截器提示
  } finally {
    uploading.value = false
  }
}

async function loadLogs(): Promise<void> {
  logsLoading.value = true
  try {
    const page = await listImportLogs(logPage.value, logSize)
    logs.value = page.items
    logTotal.value = page.total
  } catch {
    logs.value = []
    logTotal.value = 0
  } finally {
    logsLoading.value = false
  }
}

async function handleExport(kind: ExportKind): Promise<void> {
  exporting.value = kind
  try {
    await exportCsv(kind)
    ElMessage.success('导出已开始下载')
  } catch {
    // 403/网络错误已提示
  } finally {
    exporting.value = ''
  }
}

function statusType(status: string): 'success' | 'warning' | 'danger' {
  if (status === 'SUCCESS') return 'success'
  if (status === 'PARTIAL') return 'warning'
  return 'danger'
}

function statusLabel(status: string): string {
  return { SUCCESS: '成功', PARTIAL: '部分成功', FAILED: '失败' }[status] ?? status
}

onMounted(loadLogs)
</script>

<template>
  <div class="page">
    <PageHeader title="系统工具" subtitle="批量导入 / 导出 CSV；错误行给出行号、字段与原因" />

    <el-tabs v-model="tab">
      <el-tab-pane label="数据导入" name="import">
        <el-card shadow="never">
          <el-form label-width="96px" class="form">
            <el-form-item label="导入目标">
              <el-radio-group v-model="target">
                <el-radio-button value="readers">读者</el-radio-button>
                <el-radio-button value="items">馆藏副本</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="CSV 文件">
              <el-upload
                :auto-upload="false"
                :limit="1"
                accept=".csv"
                :on-change="onFileChange"
                :on-remove="() => (file = null)"
              >
                <el-button>选择文件</el-button>
                <template #tip>
                  <div class="tip">仅 .csv，UTF-8；建议先下载模板按列填写</div>
                </template>
              </el-upload>
            </el-form-item>
            <el-form-item>
              <el-button @click="handleTemplate">下载模板</el-button>
              <el-button type="primary" :loading="uploading" @click="handleImport">上传并校验</el-button>
            </el-form-item>
          </el-form>

          <el-alert
            type="info"
            :closable="false"
            show-icon
            title="整批事务：任意一行校验失败则整批不落库，返回逐行原因。"
          />

          <template v-if="result">
            <el-divider content-position="left">本次导入结果</el-divider>
            <el-descriptions :column="4" border size="small">
              <el-descriptions-item label="批次">#{{ result.log_id }}</el-descriptions-item>
              <el-descriptions-item label="总行数">{{ result.total_rows }}</el-descriptions-item>
              <el-descriptions-item label="成功">{{ result.success_rows }}</el-descriptions-item>
              <el-descriptions-item label="失败">{{ result.failed_rows }}</el-descriptions-item>
            </el-descriptions>
            <el-table v-if="result.errors?.length" :data="result.errors" border size="small" class="mt">
              <el-table-column prop="row" label="行号" width="80" />
              <el-table-column prop="field" label="字段" width="160">
                <template #default="{ row }"><span class="mono">{{ row.field }}</span></template>
              </el-table-column>
              <el-table-column prop="reason" label="原因" min-width="240" />
            </el-table>
          </template>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="导入历史" name="logs">
        <el-card shadow="never">
          <el-table v-loading="logsLoading" :data="logs" border size="small" empty-text="还没有导入批次">
            <el-table-column prop="log_id" label="批次" width="90">
              <template #default="{ row }"><span class="mono">#{{ row.log_id }}</span></template>
            </el-table-column>
            <el-table-column prop="target_table" label="目标表" width="140">
              <template #default="{ row }"><span class="mono">{{ row.target_table }}</span></template>
            </el-table-column>
            <el-table-column prop="file_name" label="文件" min-width="180" show-overflow-tooltip />
            <el-table-column prop="total_rows" label="总行数" width="90" align="right" />
            <el-table-column prop="success_rows" label="成功" width="90" align="right" />
            <el-table-column prop="failed_rows" label="失败" width="90" align="right" />
            <el-table-column prop="status" label="状态" width="110">
              <template #default="{ row }">
                <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="started_at" label="时间" width="160">
              <template #default="{ row }">{{ formatDateTime(row.started_at) }}</template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-if="logTotal > logSize"
            class="pager"
            :current-page="logPage"
            :page-size="logSize"
            :total="logTotal"
            background
            layout="prev, pager, next, total"
            @current-change="(p: number) => { logPage = p; loadLogs() }"
          />
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="数据导出" name="export">
        <el-card shadow="never">
          <el-space>
            <el-button :loading="exporting === 'loans'" @click="handleExport('loans')">导出借阅记录</el-button>
            <el-button :loading="exporting === 'fines'" @click="handleExport('fines')">导出罚款记录</el-button>
            <el-button :loading="exporting === 'readers'" @click="handleExport('readers')">导出读者名单</el-button>
          </el-space>
          <el-text type="info" size="small" class="tip">
            导出为 UTF-8 BOM CSV，Excel 可直接打开；大数据量请分批导出。
          </el-text>
        </el-card>
      </el-tab-pane>
    </el-tabs>

    <el-card shadow="never" class="note">
      <template #header>SQL 演示（只读）</template>
      <el-text size="small">
        视图 / 函数 / 触发器 / 存储过程 / 事件 / 权限 / 演示查询的完整脚本见
        <span class="mono">db/mysql/02_views.sql</span>、<span class="mono">04_procedures.sql</span>、
        <span class="mono">09_demo_queries.sql</span>（A 的 T22–T28）。答辩时由 E 的演示脚本或
        数据库客户端执行，前端不提供任意 SQL 执行入口（防注入）。
      </el-text>
    </el-card>
  </div>
</template>

<style scoped>
.form {
  max-width: 720px;
}

.tip {
  color: var(--el-text-color-secondary);
  font-size: 12px;
}

.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.mt {
  margin-top: 12px;
}

.pager {
  margin-top: 12px;
  justify-content: flex-end;
}

.note {
  margin-top: 14px;
}
</style>
