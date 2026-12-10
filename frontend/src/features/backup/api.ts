import { api } from '@/api/client'

import type { BackupFile, BackupList } from './types'

export function listBackups(): Promise<BackupList> {
  return api.get<BackupList>('/backups')
}

export function createBackup(): Promise<BackupFile> {
  return api.post<BackupFile>('/backups')
}
