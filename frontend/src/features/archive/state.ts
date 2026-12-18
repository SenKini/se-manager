import type { ArchiveBatch, ArchiveBatchItem } from './types'

const STORAGE_KEY = 'se-manager:archive-batch'

/** 与后端 `/archive/execute` 的单批上限保持一致。 */
export const MAX_ARCHIVE_ITEMS = 200

export function saveBatch(batch: ArchiveBatch): void {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(batch))
}

/** 只接受带源路径的条目，缺少源路径的缓存条目直接丢弃。 */
function usable(item: ArchiveBatchItem | null | undefined): item is ArchiveBatchItem {
  return Boolean(item?.path)
}

export function loadBatch(): ArchiveBatch | null {
  const raw = sessionStorage.getItem(STORAGE_KEY)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as Partial<ArchiveBatch>
    const items = (parsed.items ?? []).filter(usable)
    if (items.length === 0) return null
    return { items }
  } catch {
    return null
  }
}

export function clearBatch(): void {
  sessionStorage.removeItem(STORAGE_KEY)
}

export function formatSize(bytes: number): string {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + ' MB'
  return (bytes / 1024 / 1024 / 1024).toFixed(2) + ' GB'
}
