import { api } from '@/api/client'

import type {
  ArchivableDownload,
  ArchiveItemInput,
  ArchiveMode,
  ArchiveResult,
  ArchiveSource,
  ArchiveSubdir,
  Preflight,
  ScanScope,
} from './types'

export function fetchPreflight(): Promise<Preflight> {
  return api.get<Preflight>('/archive/preflight')
}

export function listArchiveDownloads(): Promise<{ items: ArchivableDownload[]; total: number }> {
  return api.get<{ items: ArchivableDownload[]; total: number }>('/archive/downloads')
}

export function listArchiveSubdirs(): Promise<{ root: string; items: ArchiveSubdir[] }> {
  return api.get<{ root: string; items: ArchiveSubdir[] }>('/archive/subdirs')
}

export function scanScope(path: string): Promise<ScanScope> {
  return api.post<ScanScope>('/archive/scan', { path })
}

export function previewCodes(typeIds: (number | null)[]): Promise<{ codes: (string | null)[] }> {
  return api.post<{ codes: (string | null)[] }>('/archive/preview-codes', { type_ids: typeIds })
}

export function executeArchive(
  source: ArchiveSource,
  items: ArchiveItemInput[],
  mode: ArchiveMode = 'incremental',
): Promise<ArchiveResult> {
  return api.post<ArchiveResult>('/archive/execute', { source, mode, items })
}
