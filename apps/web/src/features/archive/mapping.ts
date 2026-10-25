import type { ArchiveBatchItem, ArchiveItemInput } from './types'

function orNull<T>(value: T | null | undefined): T | null {
  return value ?? null
}

export function toInput(item: ArchiveBatchItem): ArchiveItemInput {
  return {
    download_id: orNull(item.download_id),
    path: orNull(item.path),
    title: orNull(item.title),
    alias: orNull(item.alias),
    type_id: orNull(item.type_id),
    author_id: orNull(item.author_id),
    correction_id: orNull(item.correction_id),
    date: orNull(item.date),
    remark: orNull(item.remark),
    cover_path: orNull(item.cover_path),
    extras: orNull(item.extras) ?? [],
    children: orNull(item.children) ?? [],
  }
}
