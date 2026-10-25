import { api } from '@/api/client'

import type {
  ConfigDeleteResult,
  ConfigInput,
  ConfigListParams,
  ConfigPage,
  ConfigStats,
  DirConfig,
  PathState,
} from './types'

function query(params: ConfigListParams): string {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.size) search.set('size', String(params.size))
  if (params.keyword) search.set('keyword', params.keyword)
  if (params.type_id) search.set('type_id', String(params.type_id))
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function listConfigs(params: ConfigListParams = {}): Promise<ConfigPage> {
  return api.get<ConfigPage>(`/configs${query(params)}`)
}

export function fetchConfigStats(): Promise<ConfigStats[]> {
  return api.get<ConfigStats[]>('/configs/stats')
}

export function getConfig(id: number): Promise<DirConfig> {
  return api.get<DirConfig>(`/configs/${id}`)
}

export function createConfig(payload: ConfigInput): Promise<DirConfig> {
  return api.post<DirConfig>('/configs', payload)
}

export function updateConfig(id: number, payload: Partial<ConfigInput>): Promise<DirConfig> {
  return api.patch<DirConfig>(`/configs/${id}`, payload)
}

export function deleteConfigs(ids: number[]): Promise<ConfigDeleteResult> {
  return api.post<ConfigDeleteResult>('/configs/delete', { ids })
}

export function setMainConfig(id: number): Promise<DirConfig> {
  return api.post<DirConfig>(`/configs/${id}/main`)
}

export function inspectDir(path: string): Promise<PathState> {
  return api.post<PathState>('/configs/inspect-dir', { path })
}

export function ensureDir(path: string): Promise<PathState> {
  return api.post<PathState>('/configs/ensure-dir', { path })
}
