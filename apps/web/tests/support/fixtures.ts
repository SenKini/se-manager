import type { DictNode } from '@/features/dictionary/types'

/** 字典大类节点：默认是「大类」层级（depth 1）。 */
export function dictNode(overrides: Partial<DictNode> = {}): DictNode {
  return {
    id: 1,
    parent_id: null,
    key: null,
    value: null,
    label: '大类',
    depth: 1,
    builtin: true,
    children: [],
    ...overrides,
  }
}

/** 一级资源类型节点：默认漫画（201）。 */
export function resourceTypeNode(overrides: Partial<DictNode> = {}): DictNode {
  return dictNode({
    id: 201,
    parent_id: 2,
    key: 'COMIC',
    value: 'comic',
    label: '漫画',
    depth: 2,
    ...overrides,
  })
}

export const RESOURCE_TYPES: DictNode[] = [
  resourceTypeNode(),
  resourceTypeNode({ id: 203, key: 'ANIME', value: 'anime', label: '动画' }),
]

/** 资源类型树：漫画（201）没有下级、动画（203）挂剧集（606）。 */
export function resourceTypeTree(): DictNode {
  const anime = resourceTypeNode({ id: 203, key: 'ANIME', value: 'anime', label: '动画' })
  anime.children = [
    dictNode({
      id: 606,
      parent_id: 203,
      key: 'episode',
      value: 'episode',
      label: '剧集',
      depth: 3,
    }),
  ]
  const root = dictNode({ id: 2, label: '资源类型' })
  root.children = [resourceTypeNode(), anime]
  return root
}
