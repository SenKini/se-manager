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
 * 一级资源只列 201–205；二级资源只列上级类型下的二级类型（三级节点，如 606 剧集）。
 * 上级类型还没有二级类型时退回上级类型本身，否则二级资源会没有可选类型。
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

  const options =
    parentNode.children.length > 0
      ? toOptions(parentNode.children, parentNode.label)
      : [{ id: parentNode.id, label: parentNode.label }]
  return withCurrent(options, currentId, currentLabel)
}
/** 一级类型 + 各自的二级类型，label 形如「动画 / 剧集」，用于筛选与展示。 */
export function flatTypeOptions(roots: DictNode[]): TypeOption[] {
  const root = findById(roots, RESOURCE_TYPE_ROOT_ID)
  if (root === null) return []
  return root.children.flatMap((node) => [
    { id: node.id, label: node.label },
    ...toOptions(node.children, node.label),
  ])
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
