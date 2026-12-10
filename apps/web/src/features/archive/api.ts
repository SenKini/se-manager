import { api } from '@/api/client'

import type {
  ArchiveItemInput,
  ArchiveMode,
  ArchivePrecheck,
  ArchiveResult,
  ArchiveSubdirListing,
  PreviewCodeItem,
  PreviewCodes,
  ScanScope,
} from './types'

export function listArchiveSubdirs(path?: string): Promise<ArchiveSubdirListing> {
  const query = path ? `?path=${encodeURIComponent(path)}` : ''
  return api.get<ArchiveSubdirListing>('/archive/subdirs' + query)
}

export function scanScope(path: string): Promise<ScanScope> {
  return api.post<ScanScope>('/archive/scan', { path })
}

export function previewCodes(items: PreviewCodeItem[]): Promise<PreviewCodes> {
  return api.post<PreviewCodes>('/archive/preview-codes', { items })
}

export function executeArchive(
  items: ArchiveItemInput[],
  mode: ArchiveMode = 'incremental',
): Promise<ArchiveResult> {
  return api.post<ArchiveResult>('/archive/execute', { mode, items })
}

export function precheckArchive(
  items: ArchiveItemInput[],
  mode: ArchiveMode = 'incremental',
): Promise<ArchivePrecheck> {
  return api.post<ArchivePrecheck>('/archive/precheck', { mode, items })
}
