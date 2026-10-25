import { blankToNull } from '@/lib/text'

import type { ExtraInput } from './types'

export { blankToNull }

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
