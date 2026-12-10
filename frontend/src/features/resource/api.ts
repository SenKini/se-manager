import { api } from '@/api/client'
import { queryString } from '@/api/download'

import type {
  BatchFillResult,
  CoverAssignResult,
  CoverMode,
  DeleteResult,
  Resource,
  ResourceBatchFields,
  ResourceInput,
  ResourceListParams,
  ResourcePage,
} from './types'

export function listResources(params: ResourceListParams = {}): Promise<ResourcePage> {
  return api.get<ResourcePage>('/resources' + queryString(params))
}

export function getResource(id: number): Promise<Resource> {
  return api.get<Resource>(`/resources/${id}`)
}

/** 二级条目：筛选、分页与排序口径同一级列表，范围收敛到该父级。 */
export function listChildren(
  parentId: number,
  params: ResourceListParams = {},
): Promise<ResourcePage> {
  return api.get<ResourcePage>(`/resources/${parentId}/children` + queryString(params))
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

export function assignCovers(ids: number[], mode: CoverMode): Promise<CoverAssignResult> {
  return api.post<CoverAssignResult>('/resources/covers', { ids, mode })
}

export function openResource(id: number): Promise<{ opened: string }> {
  return api.post<{ opened: string }>(`/resources/${id}/open`, {})
}

export function updateResource(id: number, payload: Partial<ResourceInput>): Promise<Resource> {
  return api.patch<Resource>(`/resources/${id}`, payload)
}

export { pickFile, pickDirectory } from '@/api/files'
export type { PickFileOptions } from '@/api/files'
