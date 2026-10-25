import type { ArchiveBatch } from './types'

const STORAGE_KEY = 'se-manager:archive-batch'

export function saveBatch(batch: ArchiveBatch): void {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(batch))
}

export function loadBatch(): ArchiveBatch | null {
  const raw = sessionStorage.getItem(STORAGE_KEY)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as ArchiveBatch
    if (!Array.isArray(parsed.items) || parsed.items.length === 0) return null
    return parsed
  } catch {
    return null
  }
}

export function clearBatch(): void {
  sessionStorage.removeItem(STORAGE_KEY)
}

export function baseName(path: string | null | undefined): string {
  if (!path) return ''
  const name = path.split(/[\\/]/).pop() ?? ''
  return name
}

export function fileStem(path: string | null | undefined): string {
  const name = baseName(path)
  const index = name.lastIndexOf('.')
  return index > 0 ? name.slice(0, index) : name
}

export function formatSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
  return (bytes / 1024 / 1024 / 1024).toFixed(2) + ' GB'
}
