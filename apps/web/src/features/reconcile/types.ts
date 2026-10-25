/** 对账领域常量与接口类型（R-035 – R-038，设计 19 / 20）。 */

export const DIR_TYPE_ARCHIVE = 401
export const DIR_TYPE_RESOURCE = 402

export const KIND_ALL = 'all' as const
export const KIND_FILE_MISSING = 'file_missing'
export const KIND_UNREGISTERED = 'unregistered_file'
export const KIND_DUPLICATE_CODE = 'duplicate_code'
export const KIND_SEQUENCE = 'sequence_anomaly'
export const KIND_ORPHAN_EXTRA = 'orphan_extra'

export const KIND_ORDER = [
  KIND_FILE_MISSING,
  KIND_UNREGISTERED,
  KIND_DUPLICATE_CODE,
  KIND_SEQUENCE,
  KIND_ORPHAN_EXTRA,
] as const

export type DiffKind = (typeof KIND_ORDER)[number]
export type DiffKindFilter = DiffKind | typeof KIND_ALL

export const KIND_LABELS: Record<DiffKindFilter, string> = {
  all: '全部',
  file_missing: '文件缺失',
  unregistered_file: '未登记文件',
  duplicate_code: '重复编号',
  sequence_anomaly: '流水号异常',
  orphan_extra: '孤儿扩展值',
}

export type JobStatus = 'running' | 'done' | 'cancelled' | 'failed'

export interface TypeLabel {
  id: number
  label: string
}

export interface ReconcileScope {
  dir_type_id: number
  type_ids: number[]
  all_types: boolean
  dir_type_label: string
  type_labels: TypeLabel[]
  root: string
}

export interface ReconcileSummary {
  job_id: string
  status: JobStatus
  scope: ReconcileScope
  started_at: string
  finished_at: string | null
  elapsed_seconds: number
  scanned: number
  total: number
  current: string | null
  counts: Record<DiffKind, number>
  total_diffs: number
  skipped_dirs: string[]
  error: string | null
}

export interface DiffItem {
  kind: DiffKind
  code: string | null
  title: string | null
  path: string | null
  reason: string
}

export interface DiffPage {
  kind: DiffKindFilter
  kind_label: string
  items: DiffItem[]
  total: number
  offset: number
  limit: number
}

export interface ReconcileStart {
  dir_type_id: number
  type_ids: number[]
}
