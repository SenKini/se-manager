import { RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import type { DictNode } from '@/features/dictionary/types'

export interface TypeOption {
  id: number
  label: string
}

function findById(nodes: DictNode[], id: number | null): DictNode | null {
  if (id === null) return null
  for (const node of nodes) {
    if (node.id === id) return node
    const found = findById(node.children, id)
    if (found !== null) return found
  }
  return null
}

function toOptions(nodes: DictNode[], prefix = ''): TypeOption[] {
  return nodes.map((node) => ({
    id: node.id,
    label: prefix === '' ? node.label : prefix + ' / ' + node.label,
  }))
}

function withCurrent(
  options: TypeOption[],
  currentId: number | null,
  currentLabel: string | null,
): TypeOption[] {
  if (currentId === null || options.some((item) => item.id === currentId)) return options
  return [...options, { id: currentId, label: currentLabel ?? String(currentId) }]
}

/**
 * 一级资源只列 201–205；二级资源只列上级类型下的三级节点。
 * 上级类型已经有二级类型时不再把上级类型本身列进选项；只有还没有二级类型时才退回上级类型。
 */
export function buildTypeOptions(input: {
  roots: DictNode[]
  child: boolean
  parentTypeId: number | null
  currentId: number | null
  currentLabel: string | null
}): TypeOption[] {
  const { roots, child, parentTypeId, currentId, currentLabel } = input
  const root = findById(roots, RESOURCE_TYPE_ROOT_ID)
  if (root === null) return withCurrent([], currentId, currentLabel)

  const parentNode = child ? findById(root.children, parentTypeId) : null
  if (parentNode === null) return withCurrent(toOptions(root.children), currentId, currentLabel)

  if (parentNode.children.length > 0) return toOptions(parentNode.children, parentNode.label)
  return withCurrent([{ id: parentNode.id, label: parentNode.label }], currentId, currentLabel)
}
/** 一级资源类型节点（201–205），资源列表的分类 tab 用它。 */
export function topTypeNodes(roots: DictNode[]): DictNode[] {
  return findById(roots, RESOURCE_TYPE_ROOT_ID)?.children ?? []
}

/** 该类型下挂的二级类型节点；没有二级类型时退回类型自身（二级资源沿用上级类型）。 */
export function childTypeNodes(roots: DictNode[], typeId: number | null): DictNode[] {
  if (typeId === null) return []
  const node = findById(roots, typeId)
  if (node === null) return []
  return node.children.length > 0 ? node.children : [node]
}

/** 二级条目未显式选类型时的默认类型：上级类型下的第一个二级类型。 */
export function defaultChildTypeId(roots: DictNode[], parentTypeId: number | null): number | null {
  if (parentTypeId === null) return null
  const parent = findById(roots, parentTypeId)
  return parent?.children[0]?.id ?? parentTypeId
}

/** 类型 id → 展示用 label；找不到时退回 id。 */
export function typeLabelOf(roots: DictNode[], typeId: number | null, fallback = '—'): string {
  if (typeId === null) return fallback
  return findById(roots, typeId)?.label ?? fallback
}

/** 该类型在字典树中是否还有下一级（二级）类型；用于决定是否展示「二级」入口。 */
export function typeHasChildren(roots: DictNode[], typeId: number | null): boolean {
  if (typeId === null) return false
  const node = findById(roots, typeId)
  return node !== null && node.children.length > 0
}
