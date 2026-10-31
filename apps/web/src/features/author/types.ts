export interface AuthorType {
  id: number
  key: string | null
  label: string
}

export interface Author {
  id: number
  name: string
  favorite_status_id: number | null
  favorite_status_label: string | null
  deadline: string | null
  remark: string | null
  types: AuthorType[]
}

export interface AuthorInput {
  name: string
  favorite_status_id?: number | null
  deadline?: string | null
  remark?: string | null
  type_ids?: number[]
}

export interface AuthorBatchFields {
  favorite_status_id?: number | null
  deadline?: string | null
  type_ids?: number[] | null
}

export interface AuthorBatchResult {
  updated: number[]
  skipped: AuthorSkippedItem[]
}

export type AuthorSortField = 'name' | 'favorite_status' | 'deadline' | 'remark'

export type AuthorListParams = {
  keyword?: string
  favorite_status_id?: number
  type_id?: number
  sort_by?: AuthorSortField
  sort_order?: 'asc' | 'desc'
  page?: number
  size?: number
}

export interface AuthorPage {
  items: Author[]
  total: number
  page: number
  size: number
}

export interface AuthorStats {
  total: number
  complete: number
  partial: number
  unknown: number
  untagged: number
}

export interface AuthorOption {
  id: number
  name: string
}

export interface AuthorDeletePreview {
  author: { id: number; name: string }
  root_resources: number
  child_resources: number
  types: number
  files: number
}

export interface AuthorSkippedItem {
  id: number
  name: string
  reason: string
}

export interface AuthorDeleteResult {
  deleted: number[]
  skipped: AuthorSkippedItem[]
  root_resources: number
  child_resources: number
  files_deleted: string[]
  files_skipped: { path: string; reason: string }[]
}
