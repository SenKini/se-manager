import { computed, ref } from 'vue'

import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID } from '@/features/dictionary/types'

import { topTypeNodes } from './typeOptions'

import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'

/**
 * 资源列表与二级资源页共用的字典选项。
 *
 * 一次取回类型树（分类 tab / 二级入口都要用）、修正情况与作者；
 * 失败时交给调用方的 onError 展示，页面自己不再各写一份加载逻辑。
 */
export function useResourceOptions(onError?: (message: string) => void) {
  const roots = ref<DictNode[]>([])
  const corrections = ref<DictNode[]>([])
  const authors = ref<AuthorOption[]>([])

  /** 一级资源类型（201–205），列表页的分类 tab 用。 */
  const categories = computed(() => topTypeNodes(roots.value))

  async function load(withAuthors = true): Promise<void> {
    try {
      const [tree, correctionList, authorList] = await Promise.all([
        fetchTree(),
        listOptions(RESOURCE_CORRECTION_ROOT_ID),
        withAuthors ? listAuthorOptions() : Promise.resolve<AuthorOption[]>([]),
      ])
      roots.value = tree.roots
      corrections.value = correctionList
      authors.value = authorList
    } catch (cause) {
      onError?.(cause instanceof Error ? cause.message : String(cause))
    }
  }

  return { roots, categories, corrections, authors, load }
}
