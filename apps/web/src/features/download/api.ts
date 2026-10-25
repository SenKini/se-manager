import { api } from '@/api/client'

import type {
  ArchiveDownloadResult,
  DownloadDeleteResult,
  DownloadInput,
  DownloadListParams,
  DownloadPage,
  DownloadRecord,
  DownloadStats,
  PromoteResult,
} from './types'

function query(params: DownloadListParams): string {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.size) search.set('size', String(params.size))
  if (params.keyword) search.set('keyword', params.keyword)
  if (params.status_id) search.set('status_id', String(params.status_id))
  if (params.type_id) search.set('type_id', String(params.type_id))
  if (params.date_from) search.set('date_from', params.date_from)
  if (params.date_to) search.set('date_to', params.date_to)
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function listDownloads(params: DownloadListParams = {}): Promise<DownloadPage> {
  return api.get<DownloadPage>(`/downloads${query(params)}`)
}

export function fetchDownloadStats(): Promise<DownloadStats> {
  return api.get<DownloadStats>('/downloads/stats')
}

export function getDownload(id: number): Promise<DownloadRecord> {
  return api.get<DownloadRecord>(`/downloads/${id}`)
}

export function createDownload(payload: DownloadInput): Promise<DownloadRecord> {
  return api.post<DownloadRecord>('/downloads', payload)
}

export function updateDownload(
  id: number,
  payload: Partial<DownloadInput>,
): Promise<DownloadRecord> {
  return api.patch<DownloadRecord>(`/downloads/${id}`, payload)
}

export function promoteDownloads(ids: number[]): Promise<PromoteResult> {
  return api.post<PromoteResult>('/downloads/promote', { ids })
}

export function archiveDownloads(ids: number[]): Promise<ArchiveDownloadResult> {
  return api.post<ArchiveDownloadResult>('/downloads/archive', { ids })
}

export function deleteDownloads(ids: number[]): Promise<DownloadDeleteResult> {
  return api.post<DownloadDeleteResult>('/downloads/delete', { ids })
}
