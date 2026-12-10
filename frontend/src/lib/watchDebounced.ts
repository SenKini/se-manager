import { onScopeDispose, watch, type Ref } from 'vue'

/**
 * 输入框筛选的防抖监听：关键字逐字输入只发最后一次请求。
 *
 * 组件销毁时清掉未触发的定时器，避免卸载后再拉一次列表。
 */
export function watchDebounced(
  source: Ref<unknown>,
  callback: () => void,
  delay = 250,
): void {
  let timer: ReturnType<typeof setTimeout> | undefined

  watch(source, () => {
    clearTimeout(timer)
    timer = setTimeout(callback, delay)
  })
  onScopeDispose(() => clearTimeout(timer))
}
