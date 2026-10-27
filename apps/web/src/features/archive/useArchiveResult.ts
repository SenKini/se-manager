import type { ArchiveBatchItem, ArchiveResult } from './types'

export interface PruneOutcome {
  /** 剔除已成功条目后剩下的清单（只留失败项）。 */
  items: ArchiveBatchItem[]
  /** 清单已空：调用方应清掉 sessionStorage 里的批次。 */
  shouldClear: boolean
}

/**
 * 执行结束后把「已成功」的条目从确认清单里剔掉，只保留失败项。
 *
 * `result.errors[].index` 指向 `submitted` 里的下标，因此必须先按提交顺序取 key，
 * 再回头过滤整份清单——不能直接用 index 去砍清单（清单可能已增删过）。
 */
export function pruneItems(
  items: ArchiveBatchItem[],
  submitted: ArchiveBatchItem[],
  result: ArchiveResult | null,
): PruneOutcome {
  const failed = new Set((result?.errors ?? []).map((issue) => issue.index))
  const submittedKeys = new Set(submitted.map((row) => row.key))
  const failedKeys = new Set(
    submitted.filter((_row, index) => failed.has(index)).map((row) => row.key),
  )
  const kept = items.filter((item) => !submittedKeys.has(item.key) || failedKeys.has(item.key))
  return { items: kept, shouldClear: kept.length === 0 }
}
