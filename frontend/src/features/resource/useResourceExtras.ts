import { ref } from 'vue'

import { listFields } from '@/features/field/api'

import type { FieldDefinition } from '@/features/field/types'

/**
 * 扩展字段列：按类型的字段定义取列。
 *
 * 「全部」分类不展示扩展列，所以传空数组即可；二级资源页一次会传上级类型下的多个二级类型，
 * 这里按字段 id 去重后合并，顺序沿用定义的 sort_order。
 */
export function useResourceExtras(onError?: (message: string) => void) {
  const fields = ref<FieldDefinition[]>([])

  async function load(typeIds: number[]): Promise<void> {
    const unique = [...new Set(typeIds)]
    if (unique.length === 0) {
      fields.value = []
      return
    }
    try {
      const lists = await Promise.all(unique.map((typeId) => listFields(typeId)))
      const merged = new Map<number, FieldDefinition>()
      for (const list of lists) {
        for (const field of list) if (!merged.has(field.id)) merged.set(field.id, field)
      }
      fields.value = [...merged.values()].sort(
        (left, right) => left.sort_order - right.sort_order || left.id - right.id,
      )
    } catch (cause) {
      fields.value = []
      onError?.(cause instanceof Error ? cause.message : String(cause))
    }
  }

  return { fields, load }
}
