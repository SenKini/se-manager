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
 * 一级资源只列 201–205；二级资源列上级类型（默认继承）与其下的三级节点（如 606 剧集），
 * 保证编辑已存的三级类型时不会退化成裸数字（R-016 / 需求 §3.2）。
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

  const options = [
    { id: parentNode.id, label: parentNode.label },
    ...toOptions(parentNode.children, parentNode.label),
  ]
  return withCurrent(options, currentId, currentLabel)
}
