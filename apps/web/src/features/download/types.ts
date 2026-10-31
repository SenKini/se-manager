/** 下载状态固定 id（0002_seed.sql，字典大类 1）。 */
export const DOWNLOAD_STATUS_ROOT_ID = 1
export const STATUS_PENDING = 101
export const STATUS_DOWNLOADED = 102
export const STATUS_ARCHIVED = 103

export interface DownloadRecord {
  id: number
  url: string
  author: string | null
  type_id: number | null
  date: string | null
  unzip_code: string | null
  extraction_code: string | null
  download_status_id: number
  remark: string | null
  path: string | null
  status_label: string | null
  type_label: string | null
}

export interface DownloadInput {
  url: string
  author?: string | null
  type_id?: number | null
  date?: string | null
  unzip_code?: string | null
  extraction_code?: string | null
  remark?: string | null
  path?: string | null
}

export type DownloadSortField = 'url' | 'author' | 'type' | 'date' | 'status' | 'path'

export type DownloadListParams = {
  page?: number
  size?: number
  keyword?: string
  status_id?: number
  type_id?: number
  date_from?: string
  date_to?: string
  sort_by?: DownloadSortField
  sort_order?: 'asc' | 'desc'
}

export interface DownloadPage {
  items: DownloadRecord[]
  total: number
  page: number
  size: number
}

export interface DownloadStats {
  total: number
  pending: number
  downloaded: number
  archived: number
}

export interface RejectedItem {
  id: number
  url: string
  reason: string
}

export interface PromoteResult {
  promoted: number
  rejected: RejectedItem[]
}

export interface DownloadDeleteResult {
  deleted: number[]
  skipped: { id: number; reason: string }[]
}

export interface ArchiveDownloadResult {
  archived: number
  rejected: RejectedItem[]
}
