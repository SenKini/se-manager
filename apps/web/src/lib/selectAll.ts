import { computed, ref } from 'vue'

/** 一次拉取的分页大小：与后端 `size` 上限 200 一致。 */
export const PAGE_FETCH_SIZE = 200

export interface PageResult<T> {
  items: T[]
  total: number
}

export type PageFetcher<T> = (page: number, size: number) => Promise<PageResult<T>>

export interface SelectAllOptions {
  /** 每页拉取条数，默认 200（后端上限）。 */
  size?: number
  /** 拉取失败时的回调，由页面决定把消息放到哪里。 */
  onError?: (message: string) => void
}

/**
 * 按页拉取当前筛选结果的全部 id，直到凑够 `total` 或遇到空页。
 *
 * 去重保序，供「全选当前筛选结果」使用；批量提交仍由 `lib/chunk.ts` 按 200 切片。
 */
export async function collectIds<T extends { id: number }>(
  fetchPage: PageFetcher<T>,
  { size = PAGE_FETCH_SIZE }: { size?: number } = {},
): Promise<number[]> {
  const ids: number[] = []
  const seen = new Set<number>()
  let total = Number.POSITIVE_INFINITY
  for (let page = 1; ids.length < total; page += 1) {
    const data = await fetchPage(page, size)
    total = data.total
    if (data.items.length === 0) break
    for (const item of data.items) {
      if (seen.has(item.id)) continue
      seen.add(item.id)
      ids.push(item.id)
    }
  }
  return ids
}

/** 列表页全选态：`ids` 非空即视为「已全选当前筛选结果」。 */
export function useSelectAll<T extends { id: number }>(
  fetchPage: PageFetcher<T>,
  { size = PAGE_FETCH_SIZE, onError }: SelectAllOptions = {},
) {
  const ids = ref<number[]>([])
  const loading = ref(false)
  const all = computed(() => ids.value.length > 0)

  async function selectAll() {
    loading.value = true
    try {
      ids.value = await collectIds(fetchPage, { size })
    } catch (cause) {
      onError?.(cause instanceof Error ? cause.message : String(cause))
    } finally {
      loading.value = false
    }
  }

  function clear() {
    ids.value = []
  }

  return { ids, loading, all, selectAll, clear }
}
