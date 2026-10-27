export type ImportKind = 'resource' | 'download' | 'author'

export type ImportMode = 'incremental' | 'overwrite'

export interface ImportErrorRow {
  row: number
  message: string
}

export interface ImportReport {
  kind: ImportKind
  mode: ImportMode
  total: number
  valid: number
  errors: ImportErrorRow[]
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
