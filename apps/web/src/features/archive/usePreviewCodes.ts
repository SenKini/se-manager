import { ref } from 'vue'

import { previewCodes } from './api'
import type { ArchiveBatchItem, PreviewCodeItem } from './types'

function previewItem(row: ArchiveBatchItem): PreviewCodeItem {
  return {
    type_id: row.type_id ?? null,
    children: (row.children ?? []).map((child) => child.type_id ?? null),
  }
}

/** 按「一级 → 其二级」的真实顺序预览编号；只读，不推进流水号。 */
export function usePreviewCodes() {
  const codes = ref<Record<string, string>>({})
  const childCodes = ref<Record<string, string>>({})

  function clear() {
    codes.value = {}
    childCodes.value = {}
  }

  async function refresh(rows: ArchiveBatchItem[]) {
    if (rows.length === 0) {
      clear()
      return
    }
    try {
      const data = await previewCodes(rows.map(previewItem))
      const next: Record<string, string> = {}
      const nextChildren: Record<string, string> = {}
      rows.forEach((row, index) => {
        const code = data.codes[index]
        if (code) next[row.key] = code
        const childRows = data.children[index] ?? []
        ;(row.children ?? []).forEach((child, position) => {
          const childCode = childRows[position]
          if (childCode) nextChildren[row.key + '#' + child.name] = childCode
        })
      })
      codes.value = next
      childCodes.value = nextChildren
    } catch {
      clear()
    }
  }

  return { codes, childCodes, refresh }
}
