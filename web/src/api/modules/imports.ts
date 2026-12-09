import { http } from '@/api/client'
import type { Page } from '@/types/page'

/**
 * 数据导入 / 导出（B 的 T21，契约 `docs/api/T10-接口契约-v1.md` §5.10）。
 *
 * 导入用 `multipart/form-data`（字段名 `file`），后端也兼容原始 `text/csv`；
 * 整批事务：任一行失败则整批不落库，返回 FAILED 日志与逐行原因。
 */
export interface ImportErrorRow {
  row: number
  field: string
  reason: string
}

export interface ImportLogItem {
  log_id: number
  target_table: string
  file_name: string | null
  total_rows: number
  success_rows: number
  failed_rows: number
  status: 'SUCCESS' | 'PARTIAL' | 'FAILED'
  started_at: string | null
  finished_at: string | null
  errors?: ImportErrorRow[]
}

export type ImportTarget = 'readers' | 'items'
export type ExportKind = 'loans' | 'fines' | 'readers'

/** 下载模板（CSV，带 BOM，示例行） */
export async function downloadTemplate(target: ImportTarget): Promise<void> {
  const response = await http.axios.get(`/admin/import/template`, {
    params: { target },
    responseType: 'blob',
  })
  saveBlob(response.data, `${target}_template.csv`)
}

/** 上传 CSV：FormData 字段名固定 `file` */
export function importCsv(target: ImportTarget, file: File): Promise<ImportLogItem> {
  const form = new FormData()
  form.append('file', file, file.name)
  return http.post<ImportLogItem>(`/admin/import/${target}`, form, {
    params: { filename: file.name },
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function listImportLogs(page: number, size: number): Promise<Page<ImportLogItem>> {
  return http.get<Page<ImportLogItem>>('/admin/import/logs', { params: { page, size } })
}

export async function exportCsv(kind: ExportKind): Promise<void> {
  const response = await http.axios.get(`/admin/export/${kind}`, { responseType: 'blob' })
  saveBlob(response.data, `${kind}.csv`)
}

/** 触发浏览器下载（CSV 为 UTF-8 BOM，Excel 可直接打开） */
function saveBlob(data: BlobPart, filename: string): void {
  const blob = new Blob([data], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
