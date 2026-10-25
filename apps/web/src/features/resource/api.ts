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

export interface PickFileOptions {
  title?: string
  filterLabel?: string
  filterPattern?: string
  initialDir?: string
}

/** 调用后端原生文件对话框；用户取消时返回 null。 */
export async function pickFile(options: PickFileOptions = {}): Promise<string | null> {
  const result = await api.post<{ path: string | null }>('/files/pick', {
    title: options.title,
    filter_label: options.filterLabel,
    filter_pattern: options.filterPattern,
    initial_dir: options.initialDir,
  })
  return result.path
}
