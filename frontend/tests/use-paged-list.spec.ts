import { mount } from '@vue/test-utils'
import { defineComponent, ref } from 'vue'
import { describe, expect, it, vi } from 'vitest'

import { usePagedList, type PagedListOptions } from '@/lib/usePagedList'

interface Row {
  id: number
}

function pagedFetch(total: number) {
  return vi.fn(async (page: number, size: number) => {
    const start = (page - 1) * size
    const count = Math.max(0, Math.min(size, total - start))
    const items = Array.from({ length: count }, (_, index) => ({ id: start + index + 1 }))
    return { items, total }
  })
}

/** 在组件里跑 composable：初始加载走 onMounted，必须真的挂载一次。 */
function mountList(options: PagedListOptions<Row>) {
  let api: ReturnType<typeof usePagedList<Row>> | undefined
  mount(
    defineComponent({
      setup() {
        api = usePagedList<Row>(options)
        return () => null
      },
    }),
  )
  if (api === undefined) throw new Error('setup 未执行')
  return api
}

describe('usePagedList', () => {
  it('挂载后拉第一页，填好 items/total', async () => {
    const fetchPage = pagedFetch(45)

    const list = mountList({ pageSize: 20, fetchPage })

    expect(fetchPage).toHaveBeenCalledWith(1, 20)
    await vi.waitUntil(() => list.items.value.length === 20)
    expect(list.total.value).toBe(45)
    expect(list.page.value).toBe(1)
    expect(list.loading.value).toBe(false)
  })

  it('翻页用新页码重新请求', async () => {
    const fetchPage = pagedFetch(45)
    const list = mountList({ pageSize: 20, fetchPage })

    list.page.value = 3
    await vi.waitUntil(() => list.items.value[0]?.id === 41)

    expect(fetchPage).toHaveBeenLastCalledWith(3, 20)
    expect(list.items.value).toHaveLength(5)
  })

  it('applyFilter 回到第一页并先清掉选择', async () => {
    const fetchPage = pagedFetch(45)
    const onFilterReset = vi.fn()
    const list = mountList({ pageSize: 20, fetchPage, onFilterReset })
    list.page.value = 2
    await vi.waitUntil(() => list.page.value === 2 && list.items.value[0]?.id === 21)

    list.applyFilter()
    await vi.waitUntil(() => list.page.value === 1)

    expect(onFilterReset).toHaveBeenCalledTimes(1)
    expect(fetchPage).toHaveBeenLastCalledWith(1, 20)
  })

  it('resetFilters 先清条件再重新加载', async () => {
    const fetchPage = pagedFetch(0)
    const list = mountList({ pageSize: 20, fetchPage })
    const clear = vi.fn()

    list.resetFilters(clear)
    await vi.waitUntil(() => fetchPage.mock.calls.length === 2)

    expect(clear).toHaveBeenCalledTimes(1)
    expect(list.page.value).toBe(1)
  })

  it('请求失败落到 error，loading 复位', async () => {
    const fetchPage = vi.fn(async () => {
      throw new Error('后端没起来')
    })

    const list = mountList({ pageSize: 20, fetchPage })
    await vi.waitUntil(() => list.error.value !== '')

    expect(list.error.value).toBe('后端没起来')
    expect(list.loading.value).toBe(false)
    expect(list.items.value).toEqual([])
  })

  it('afterLoad 抛错也落到 error，但列表数据已就位', async () => {
    const fetchPage = pagedFetch(5)

    const list = mountList({
      pageSize: 20,
      fetchPage,
      afterLoad: () => {
        throw new Error('统计挂了')
      },
    })
    await vi.waitUntil(() => list.error.value !== '')

    expect(list.error.value).toBe('统计挂了')
    expect(list.items.value).toHaveLength(5)
  })

  it('外部传入的页码 ref 与内部共用同一个实例', async () => {
    const page = ref(2)
    const fetchPage = pagedFetch(45)

    const list = mountList({ pageSize: 20, fetchPage, page })
    await vi.waitUntil(() => list.items.value[0]?.id === 21)

    expect(list.page.value).toBe(2)
    expect(list.page).toBe(page)
  })
})
