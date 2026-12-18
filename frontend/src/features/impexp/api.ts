import { api } from '@/api/client'
import { ApiError } from '@/lib/apiError'
import { downloadPost, queryString } from '@/api/download'

import type { ExportFilters, ImportKind, ImportMode, ImportReport, ImportResult } from './types'

export const KIND_OPTIONS: { value: ImportKind; label: string }[] = [
  { value: 'resource', label: '资源' },
  { value: 'download', label: '下载记录' },
  { value: 'author', label: '作者' },
]

export function templatePath(kind: ImportKind): string {
  return '/impexp/template' + queryString({ kind })
}

export function exportPath(kind: ImportKind, filters: ExportFilters = {}): string {
  return '/impexp/export' + queryString({ kind, ...filters })
}

export async function runPreflight(
  kind: ImportKind,
  mode: ImportMode,
  content: string,
): Promise<ImportReport> {
  return api.post<ImportReport>('/impexp/preflight', { kind, mode, content })
}

export async function runImport(
  kind: ImportKind,
  mode: ImportMode,
  content: string,
): Promise<ImportResult> {
  return api.post<ImportResult>('/impexp/import', { kind, mode, content })
}

export interface ErrorSheetEntry {
  row: number | null
  message: string
}

/** 把错误信息写回原 xlsx，修正后可直接重新拖入导入。 */
export async function downloadErrorSheet(
  content: string,
  errors: ErrorSheetEntry[],
  fallbackName = 'import_errors.xlsx',
): Promise<void> {
  await downloadPost('/impexp/annotate', { content, errors }, fallbackName)
}

export function backupFromError(cause: unknown): string | null {
  if (!(cause instanceof ApiError)) return null
  const details = cause.details as { backup?: string | null } | null | undefined
  const backup = details?.backup
  return typeof backup === 'string' && backup ? backup : null
}
export function formatSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / 1024 / 1024).toFixed(1) + ' MB'
}
