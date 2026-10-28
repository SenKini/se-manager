export type ArchiveSource = 'download' | 'scan'

export interface ArchiveDir {
  id: number
  path: string
  type_id: number | null
  type_label: string | null
}

export interface Preflight {
  archive_dir: ArchiveDir | null
  data_dir: ArchiveDir | null
  archivable_downloads: number
  archive_subdirs: number
  blocked_reason: string | null
}

export interface ArchivableDownload {
  id: number
  url: string
  author: string | null
  type_id: number | null
  date: string | null
  path: string | null
  type_label: string | null
  /** 已下载路径是目录时为真，此时 `children` 是它的直接条目（R-015 / R-036）。 */
  is_dir: boolean
  children: ScanChildOption[]
}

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
  path: string
  is_dir: boolean
  size_bytes: number
  modified_at: string
  children: ScanEntry[]
}

export interface ArchiveExtraInput {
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
  download_id?: number | null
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
  source: ArchiveSource
  items: ArchiveBatchItem[]
}

export interface ArchiveResultChild {
  resource_id: number
  code: string
  title: string
}

export interface ArchiveResultItem {
  resource_id: number
  code: string
  title: string
  file_path: string
  children: ArchiveResultChild[]
  download_id?: number
  url?: string
}

export interface ArchiveErrorItem {
  index: number
  title: string
  reason: string
}

export interface ArchiveResult {
  source: ArchiveSource
  mode?: ArchiveMode
  replaced?: number
  /** 覆盖归档预检不通过时整批不动，用这个标记区分「没做」与「做了但全失败」。 */
  aborted?: boolean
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

export interface ArchiveIssue {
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
