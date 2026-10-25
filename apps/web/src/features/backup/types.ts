export interface BackupFile {
  name: string
  path: string
  size_bytes: number
  size_label: string
  created_at: string
}

export interface BackupList {
  items: BackupFile[]
  total: number
  dir: string
}
