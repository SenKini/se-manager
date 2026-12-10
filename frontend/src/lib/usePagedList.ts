import { onMounted, ref, watch, type Ref } from 'vue'

import type { PageResult } from './selectAll'

export interface PagedListOptions<T> {
  /** 每页条数，默认 20。 */
  pageSize?: number
  /** 外部已有的页码 ref；只有页码需要参与筛选记忆时传入。 */
  page?: Ref<number>
  /** 取一页数据；闭包里读页面自己的筛选条件。 */
  fetchPage: (page: number, size: number) => Promise<PageResult<T>>
  /** 每页数据到手后执行（顶部统计之类），抛错同样落到 error。 */
  afterLoad?: () => Promise<void> | void
  /** 筛选变化前丢掉选中与全选缓存。 */
  onFilterReset?: () => void
}

/**
 * 列表页共用的分页状态机：翻页、重新筛选、加载态与错误文案。
 *
 * 筛选项留在页面里——每页的筛选项不同，塞进来只会变成一堆开关；
 * 这里只收「所有列表都一样」的那部分：items/total/page/loading/error 与请求时序。
 */
export function usePagedList<T>({
  pageSize = 20,
  page: externalPage,
  fetchPage,
  afterLoad,
  onFilterReset,
}: PagedListOptions<T>) {
  const items = ref<T[]>([]) as Ref<T[]>
  const total = ref(0)
  const page = externalPage ?? ref(1)
  const loading = ref(false)
  const error = ref('')

  /** 统一错误文案：Error 取 message，其余转字符串（子 composable 传的是现成文案）。 */
  function report(cause: unknown): void {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }

  async function load(): Promise<void> {
    loading.value = true
    error.value = ''
    try {
      const data = await fetchPage(page.value, pageSize)
      items.value = data.items
      total.value = data.total
      await afterLoad?.()
    } catch (cause) {
      report(cause)
    } finally {
      loading.value = false
    }
  }

  /** 筛选条件变了：回到第一页并重新加载。 */
  function applyFilter(): void {
    onFilterReset?.()
    page.value = 1
    void load()
  }

  /** 重置按钮：先把页面自己的筛选 refs 打回默认值，再重新加载。 */
  function resetFilters(clear: () => void): void {
    clear()
    page.value = 1
    void load()
  }

  watch(page, () => void load())
  onMounted(() => void load())

  return {
    items,
    total,
    page,
    pageSize,
    loading,
    error,
    report,
    load,
    applyFilter,
    resetFilters,
  }
}
