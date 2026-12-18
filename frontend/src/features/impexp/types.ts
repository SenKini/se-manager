export type ImportKind = 'resource' | 'download' | 'author'

export const KIND_TITLES: Record<ImportKind, string> = {
  resource: '资源',
  download: '下载记录',
  author: '作者',
}

export type ImportMode = 'incremental' | 'overwrite'

export interface ImportIssueRow {
  row: number
  message: string
}

export type ImportErrorRow = ImportIssueRow

export type ImportWarningRow = ImportIssueRow

export interface ImportReport {
  kind: ImportKind
  mode: ImportMode
  total: number
  valid: number
  errors: ImportErrorRow[]
  /** Excel 自动类型转换提醒：不阻断导入，只提示核对。 */
  warnings?: ImportWarningRow[]
  warning_total?: number
}

export interface ImportResult extends ImportReport {
  created: number
  updated: number
  deleted: number
  backup: string | null
}

export interface ExportFilters {
  keyword?: string
  type_id?: number
  status_id?: number
  author_id?: number
  correction_id?: number
  date_from?: string
  date_to?: string
}
