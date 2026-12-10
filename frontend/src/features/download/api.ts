import { api } from '@/api/client'
import { queryString } from '@/api/download'

import type {
  DownloadDeleteResult,
  DownloadInput,
  DownloadListParams,
  DownloadPage,
  DownloadRecord,
  DownloadStats,
  DownloadStatusResult,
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

/** 批量标记为未下载 / 已下载（不带路径，也不参与归档）。 */
export function setDownloadStatus(ids: number[], statusId: number): Promise<DownloadStatusResult> {
  return api.post<DownloadStatusResult>('/downloads/status', { ids, status_id: statusId })
}

export function deleteDownloads(ids: number[]): Promise<DownloadDeleteResult> {
  return api.post<DownloadDeleteResult>('/downloads/delete', { ids })
}
