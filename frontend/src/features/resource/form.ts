import { ApiError } from '@/lib/apiError'
import { blankToNull } from '@/lib/text'

import type { ExtraInput } from './types'

export { blankToNull }

/** 保存失败的提示文案：稳定错误码优先，取不到再用后端消息。 */
const SAVE_ERROR_HINTS: Record<string, string> = {
  resource_code_conflict: '该资源编号已被占用，请更换编号后重试',
}

export function describeSaveError(cause: unknown): string {
  if (cause instanceof ApiError) {
    return SAVE_ERROR_HINTS[cause.code] ?? cause.message
  }
  return cause instanceof Error ? cause.message : String(cause)
}

/** 从选中的文件或目录路径推默认标题：文件去掉扩展名，目录保留原名。 */
export function titleFromPickedPath(path: string, kind: 'file' | 'dir'): string {
  const name = path.replace(/[\\/]+$/, '').split(/[\\/]/).pop() ?? ''
  if (!name) return ''
  if (kind === 'dir') return name
  const dot = name.lastIndexOf('.')
  return dot > 0 ? name.slice(0, dot) : name
}

/** 表单里可选的字典项：类型、作者、修正情况都用这个形状。 */
export interface FormOption {
  id: number
  label: string
}

/** 扩展字段输入（field_id → 文本）转成接口需要的数组。 */
export function extrasToInput(extras: Record<number, string>): ExtraInput[] {
  return Object.entries(extras).map(([fieldId, value]) => ({
    field_id: Number(fieldId),
    value: blankToNull(value),
  }))
}
