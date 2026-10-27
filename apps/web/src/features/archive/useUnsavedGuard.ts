import { onBeforeUnmount, ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { ElMessageBox } from 'element-plus'

const CONFIRM_TEXT = '确认清单还有未归档的改动，返回后将丢失。确定返回？'

/**
 * 归档确认页的离开守卫（R-021）：改过清单后，路由跳走与关窗口都要先确认。
 * 只记「有没有未归档改动」，不关心改了什么——清单本身已经落在 sessionStorage 里。
 */
export function useUnsavedGuard() {
  const dirty = ref(false)

  function markDirty() {
    dirty.value = true
  }

  function markClean() {
    dirty.value = false
  }

  function onUnload(event: BeforeUnloadEvent) {
    if (!dirty.value) return
    event.preventDefault()
    // 老浏览器只认 returnValue，赋空串即可触发原生确认。
    event.returnValue = ''
  }

  window.addEventListener('beforeunload', onUnload)
  onBeforeUnmount(() => window.removeEventListener('beforeunload', onUnload))

  onBeforeRouteLeave(async () => {
    if (!dirty.value) return true
    try {
      await ElMessageBox.confirm(CONFIRM_TEXT, '离开确认', {
        confirmButtonText: '确定返回',
        cancelButtonText: '留在本页',
        type: 'warning',
      })
      return true
    } catch {
      return false
    }
  })

  return { dirty, markDirty, markClean }
}
