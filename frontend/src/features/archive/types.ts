import type { ImportErrorRow, ImportWarningRow } from '@/features/impexp/types'

export interface ArchiveSubdir {
  name: string
  path: string
  entry_count: number
  has_subdirs: boolean
}

export interface ArchiveSubdirListing {
  root: string
  path: string
  items: ArchiveSubdir[]
}

export interface ScanEntry {
  name: string
  /** 默认标题：文件不带扩展名，目录保留原名（后端按形态给出）。 */
  title: string
  path: string
  is_dir: boolean
  size_bytes: number
  modified_at: string
  children: ScanEntry[]
}

interface ArchiveExtraInput {
  field_id: number
  value: string | null
}

export interface ArchiveChildInput {
  name: string
  title?: string | null
  alias?: string | null
  type_id?: number | null
  author_id?: number | null
  correction_id?: number | null
  date?: string | null
  remark?: string | null
  cover_path?: string | null
  extras?: ArchiveExtraInput[]
}

export interface ArchiveItemInput {
  path?: string | null
  title?: string | null
  alias?: string | null
  type_id?: number | null
  author_id?: number | null
  correction_id?: number | null
  date?: string | null
  remark?: string | null
  cover_path?: string | null
  extras?: ArchiveExtraInput[]
  children?: ArchiveChildInput[]
}

export interface ScanChildOption {
  name: string
  title: string
  path: string
  is_dir: boolean
  size_bytes: number
}

export interface ArchiveBatchItem extends ArchiveItemInput {
  key: string
  display_path: string
  size_bytes: number
  modified_at: string
  child_options: ScanChildOption[]
}

export interface DictOption {
  id: number
  label: string
  value: string | null
}

export interface ArchiveFillFields {
  type_id?: number
  author_id?: number
  correction_id?: number
  date?: string
  remark?: string
}

export type ArchiveMode = 'incremental' | 'replace'

export interface ArchiveBatch {
  items: ArchiveBatchItem[]
}

interface ArchiveResultChild {
  resource_id: number
  code: string
  title: string
}

interface ArchiveResultItem {
  resource_id: number
  code: string
  title: string
  file_path: string
  children: ArchiveResultChild[]
}

interface ArchiveErrorItem {
  index: number
  title: string
  reason: string
}

export interface ArchiveResult {
  mode?: ArchiveMode
  replaced?: number
  /** 覆盖归档预检不通过时整批不动，用这个标记区分「没做」与「做了但全失败」。 */
  aborted?: boolean
  /** 覆盖归档执行前自动生成的数据库备份路径。 */
  backup?: string | null
  succeeded: number
  failed: number
  items: ArchiveResultItem[]
  errors: ArchiveErrorItem[]
}

export interface ScanScope {
  root: string
  scope: string
  items: ScanEntry[]
  total: number
}
export interface PreviewCodeItem {
  type_id: number | null
  children: (number | null)[]
}

export interface PreviewCodes {
  codes: (string | null)[]
  children: (string | null)[][]
}

interface ArchiveIssue {
  index: number
  title: string
  reason: string
}

/** 覆盖归档将删掉的东西：数字全部来自后端，前端不自己算（R-019）。 */
export interface ArchiveReplacePreview {
  authors: string[]
  resources: number
  children: number
  files: number
}

export interface ArchivePrecheck {
  ok: boolean
  issues: ArchiveIssue[]
  replace: ArchiveReplacePreview | null
}

export interface ArchiveSheetReport {
  kind: 'archive'
  total: number
  valid: number
  children: number
  errors: ImportErrorRow[]
  warnings: ImportWarningRow[]
  warning_total: number
}

export interface ArchiveSheetImport extends ArchiveSheetReport {
  items: ArchiveItemInput[]
}
