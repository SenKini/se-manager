export interface Resource {
  id: number
  code: string
  title: string
  alias: string | null
  cover_path: string | null
  type_id: number | null
  type_key: string | null
  type_label: string | null
  author_id: number | null
  author_name: string | null
  correction_id: number | null
  correction_label: string | null
  date: string | null
  file_path: string | null
  file_type_id: number | null
  remark: string | null
  parent_id: number | null
  parent_code?: string | null
  parent_title?: string | null
  parent_type_id?: number | null
  level: number
  extras?: ExtraValue[]
}

export interface DeleteResult {
  deleted: number[]
  cascaded: number[]
  skipped: { id: number; reason: string }[]
  files_deleted: string[]
  files_skipped: { path: string; reason: string }[]
}

export interface ResourceDeleteSummary {
  deleted: number
  cascaded: number
  files: number
  filesSkipped: { path: string; reason: string }[]
  skipped: { id: number; reason: string }[]
}

export interface ResourceChildren {
  items: Resource[]
  total: number
}

export interface ResourcePage {
  items: Resource[]
  total: number
  page: number
  size: number
}

export interface ExtraValue {
  field_id: number
  field_key: string
  field_label: string
  field_type: string
  value: string | null
}

export interface ExtraInput {
  field_id: number
  value: string | null
}

export interface ResourceInput {
  title: string
  type_id?: number | null
  alias?: string | null
  cover_path?: string | null
  author_id?: number | null
  correction_id?: number | null
  date?: string | null
  file_path?: string | null
  remark?: string | null
  extras?: ExtraInput[]
  parent_id?: number | null
}

export interface ResourceBatchFields {
  title?: string
  alias?: string | null
  remark?: string | null
  type_id?: number | null
  author_id?: number | null
  correction_id?: number | null
  date?: string | null
}

export interface BatchFillResult {
  updated: number[]
  skipped: { id: number; reason: string }[]
}

export type ResourceSortField = 'code' | 'title' | 'type' | 'author' | 'correction' | 'date'

export type CoverMode = 'same_name' | 'first_in_dir'

export interface CoverSkippedItem {
  id: number
  code: string
  reason: string
}

export interface CoverAssignResult {
  updated: number[]
  skipped: CoverSkippedItem[]
}

export type ResourceListParams = {
  page?: number
  size?: number
  type_id?: number
  keyword?: string
  author_id?: number
  correction_id?: number
  date_from?: string
  date_to?: string
  sort_by?: ResourceSortField
  sort_order?: 'asc' | 'desc'
}

export interface ChildItemDraft {
  title: string
  alias: string | null
  type_id: number | null
  /** 为 null 表示「继承上级资源」，由后端按一级的作者落值（R-016）。 */
  author_id: number | null
  correction_id: number | null
  date: string | null
  cover_path: string | null
  remark: string | null
  extras: Record<number, string>
}
