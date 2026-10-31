import { computed, ref } from 'vue'

export type SortOrder = 'asc' | 'desc'

export interface SortChange {
  prop: string
  order: 'ascending' | 'descending' | null
}

/** 列表共用的列头排序状态：Element Plus 的 sort-change 转成接口参数。 */
export function useTableSort<T extends string = string>() {
  const sortBy = ref<T | null>(null)
  const sortOrder = ref<SortOrder | null>(null)

  const params = computed<{ sort_by?: T; sort_order?: SortOrder }>(() => ({
    sort_by: sortBy.value ?? undefined,
    sort_order: sortOrder.value ?? undefined,
  }))

  function onSortChange({ prop, order }: SortChange) {
    if (order === null) {
      sortBy.value = null
      sortOrder.value = null
      return
    }
    sortBy.value = prop as T
    sortOrder.value = order === 'ascending' ? 'asc' : 'desc'
  }

  return { params, onSortChange }
}
