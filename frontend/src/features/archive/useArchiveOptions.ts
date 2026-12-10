import { ref } from 'vue'

import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import {
  RESOURCE_CORRECTION_ROOT_ID,
  RESOURCE_TYPE_ROOT_ID,
  type DictNode,
} from '@/features/dictionary/types'

import type { DictOption } from './types'

/** 归档表单需要的类型树、类型、作者与修正情况选项。 */
export function useArchiveOptions() {
  const typeTree = ref<DictNode[]>([])
  const typeOptions = ref<DictOption[]>([])
  const authorOptions = ref<DictOption[]>([])
  const correctionOptions = ref<DictOption[]>([])

  async function load() {
    const tree = await fetchTree()
    typeTree.value = tree.roots
    typeOptions.value = tree.roots.find((node) => node.id === RESOURCE_TYPE_ROOT_ID)?.children ?? []
    correctionOptions.value = await listOptions(RESOURCE_CORRECTION_ROOT_ID)
    authorOptions.value = (await listAuthorOptions()).map((row) => ({
      id: row.id,
      label: row.name,
      value: null,
    }))
  }

  return { typeTree, typeOptions, authorOptions, correctionOptions, load }
}
