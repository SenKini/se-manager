import { api } from '@/api/client'

import type {
  BatchFillResult,
  DeleteResult,
  Resource,
  ResourceBatchFields,
  ResourceChildren,
  ResourceInput,
  ResourceListParams,
  ResourcePage,
} from './types'

function query(params: ResourceListParams): string {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.size) search.set('size', String(params.size))
  if (params.type_id !== undefined) search.set('type_id', String(params.type_id))
  if (params.keyword) search.set('keyword', params.keyword)
  if (params.author_id !== undefined) search.set('author_id', String(params.author_id))
  if (params.correction_id !== undefined) search.set('correction_id', String(params.correction_id))
  if (params.date_from) search.set('date_from', params.date_from)
  if (params.date_to) search.set('date_to', params.date_to)
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function listResources(params: ResourceListParams = {}): Promise<ResourcePage> {
  return api.get<ResourcePage>(`/resources${query(params)}`)
}

export function getResource(id: number): Promise<Resource> {
  return api.get<Resource>(`/resources/${id}`)
}

export function listChildren(parentId: number): Promise<ResourceChildren> {
  return api.get<ResourceChildren>(`/resources/${parentId}/children`)
}

export function deleteResources(ids: number[]): Promise<DeleteResult> {
  return api.post<DeleteResult>('/resources/delete', { ids })
}

export function batchUpdateResources(
  ids: number[],
  fields: ResourceBatchFields,
): Promise<BatchFillResult> {
  return api.post<BatchFillResult>('/resources/batch', { ids, ...fields })
}

export function createResource(payload: ResourceInput): Promise<Resource> {
  return api.post<Resource>('/resources', payload)
}

/** 封面图地址：卡片视图直接当 `<img src>` 用（后端 404 时前端回退首字）。 */
export function coverUrl(id: number): string {
  return `/api/resources/${id}/cover`
}

export function openResource(id: number): Promise<{ opened: string }> {
  return api.post<{ opened: string }>(`/resources/${id}/open`, {})
}

export function updateResource(id: number, payload: Partial<ResourceInput>): Promise<Resource> {
  return api.patch<Resource>(`/resources/${id}`, payload)
}

export { pickFile, pickDirectory } from '@/api/files'
export type { PickFileOptions } from '@/api/files'
