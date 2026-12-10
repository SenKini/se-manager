import { watch } from 'vue'

interface Slot {
  value: unknown
}

/**
 * 列表页筛选条件的会话内记忆。
 *
 * 进页面时把上次的值回填到 refs（没有记录就存下当前默认值），之后每次变化写回；
 * 这样去详情页/编辑页再回来后筛选条件还在。必须在页面自己的 watch 之前调用，
 * 回填才不会触发一次多余请求。切换左侧菜单时由 AppShell 调 clearFilters() 清空。
 */
const store = new Map<string, Record<string, unknown>>()

export function keepFilters(page: string, entries: Record<string, Slot>): void {
  const saved: Record<string, unknown> = store.get(page) ?? {}
  for (const [name, slot] of Object.entries(entries)) {
    if (name in saved) slot.value = saved[name]
    else saved[name] = slot.value
    watch(
      () => slot.value,
      (value) => {
        saved[name] = value
      },
    )
  }
  store.set(page, saved)
}

/** 切换菜单时清空全部列表筛选条件。 */
export function clearFilters(): void {
  store.clear()
}
