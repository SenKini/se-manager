import { downloadPost } from '@/api/download'
import { fileToBase64 } from '@/api/files'
import { api } from '@/api/client'

import type {
  ArchiveItemInput,
  ArchiveMode,
  ArchivePrecheck,
  ArchiveResult,
  ArchiveSheetImport,
  ArchiveSheetReport,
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

export function archiveTemplatePath(): string {
  return '/impexp/archive/template'
}

export function archiveSheetContent(file: File): Promise<string> {
  return fileToBase64(file)
}

export async function exportArchiveSheet(items: ArchiveItemInput[]): Promise<void> {
  await downloadPost('/impexp/archive/export', { items }, 'archive_list.xlsx')
}

export function preflightArchiveSheet(content: string): Promise<ArchiveSheetReport> {
  return api.post<ArchiveSheetReport>('/impexp/archive/preflight', { content })
}

export function importArchiveSheet(content: string): Promise<ArchiveSheetImport> {
  return api.post<ArchiveSheetImport>('/impexp/archive/import', { content })
}
