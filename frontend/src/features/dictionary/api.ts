import { api } from '@/api/client'

import type { DeleteResult, DictItemInput, DictItemUpdate, DictNode, DictTree } from './types'

export function fetchTree(): Promise<DictTree> {
  return api.get<DictTree>('/dictionaries/tree')
}

export function listOptions(rootId: number): Promise<DictNode[]> {
  return api.get<DictNode[]>(`/dictionaries/options?root_id=${rootId}`)
}

export function createItem(payload: DictItemInput): Promise<DictNode> {
  return api.post<DictNode>('/dictionaries/items', payload)
}

export function updateItem(id: number, payload: DictItemUpdate): Promise<DictNode> {
  return api.patch<DictNode>(`/dictionaries/items/${id}`, payload)
}

export function deleteItems(ids: number[]): Promise<DeleteResult> {
  return api.post<DeleteResult>('/dictionaries/items/delete', { ids })
}
