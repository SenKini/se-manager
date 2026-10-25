import { api } from '@/api/client'

import type { LogDetail, LogListParams, LogPage } from './types'

function query(params: LogListParams): string {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.size) search.set('size', String(params.size))
  if (params.level) search.set('level', params.level)
  if (params.keyword) search.set('keyword', params.keyword)
  if (params.date_from) search.set('date_from', params.date_from)
  if (params.date_to) search.set('date_to', params.date_to)
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function listLogs(params: LogListParams = {}): Promise<LogPage> {
  return api.get<LogPage>(`/logs${query(params)}`)
}

export function getLog(id: number): Promise<LogDetail> {
  return api.get<LogDetail>(`/logs/${id}`)
}
