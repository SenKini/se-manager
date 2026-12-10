import { ref } from 'vue'

import { ApiError } from '@/api/client'

/** 把任意异常变成给人看的文案：接口错误优先后端消息，其它异常取 message / toString。 */
export function describeError(cause: unknown): string {
  if (cause instanceof ApiError) return cause.message
  return cause instanceof Error ? cause.message : String(cause)
}

/**
 * 表单错误提示：一个文案 + 两个动作，四类表单共用同一套口径（R-022）。
 * 传字符串进来会原样显示，便于本地校验（如日期非法）与接口错误共用同一个位置。
 */
export function useFormError() {
  const message = ref('')

  function set(cause: unknown) {
    message.value = describeError(cause)
  }

  function clear() {
    message.value = ''
  }

  return { message, set, clear }
}
