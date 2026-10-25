import { api } from '@/api/client'

import type {
  FieldDefinition,
  Resource,
  ResourceInput,
  ResourceListParams,
  ResourcePage,
  ResourceTypeOption,
} from './types'

function query(params: ResourceListParams): string {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.size) search.set('size', String(params.size))
  if (params.type_id !== undefined) search.set('type_id', String(params.type_id))
  if (params.keyword) search.set('keyword', params.keyword)
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function listResources(params: ResourceListParams = {}): Promise<ResourcePage> {
  return api.get<ResourcePage>(`/resources${query(params)}`)
}

export function listResourceTypes(): Promise<ResourceTypeOption[]> {
  return api.get<ResourceTypeOption[]>('/resources/types')
}

export function listFieldDefinitions(typeId: number): Promise<FieldDefinition[]> {
  return api.get<FieldDefinition[]>(`/resources/field-definitions?type_id=${typeId}`)
}

export function getResource(id: number): Promise<Resource> {
  return api.get<Resource>(`/resources/${id}`)
}

export function createResource(payload: ResourceInput): Promise<Resource> {
  return api.post<Resource>('/resources', payload)
}

export function updateResource(id: number, payload: Partial<ResourceInput>): Promise<Resource> {
  return api.patch<Resource>(`/resources/${id}`, payload)
}
