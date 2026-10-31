import { api } from '@/api/client'
import { queryString } from '@/api/download'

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

export function listDownloads(params: DownloadListParams = {}): Promise<DownloadPage> {
  return api.get<DownloadPage>('/downloads' + queryString(params))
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
