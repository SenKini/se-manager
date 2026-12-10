import { api } from '@/api/client'

import type { DiffKindFilter, DiffPage, ReconcileStart, ReconcileSummary } from './types'

export function startJob(payload: ReconcileStart): Promise<ReconcileSummary> {
  return api.post<ReconcileSummary>('/reconcile/jobs', payload)
}

export function fetchJob(jobId: string): Promise<ReconcileSummary> {
  return api.get<ReconcileSummary>('/reconcile/jobs/' + jobId)
}

export function cancelJob(jobId: string): Promise<ReconcileSummary> {
  return api.post<ReconcileSummary>('/reconcile/jobs/' + jobId + '/cancel')
}

export function fetchDifferences(
  jobId: string,
  kind: DiffKindFilter,
  offset: number,
  limit: number,
): Promise<DiffPage> {
  const query = '?kind=' + encodeURIComponent(kind) + '&offset=' + offset + '&limit=' + limit
  return api.get<DiffPage>('/reconcile/jobs/' + jobId + '/differences' + query)
}

export function exportUrl(jobId: string, kind: DiffKindFilter): string {
  return '/api/reconcile/jobs/' + jobId + '/export?kind=' + encodeURIComponent(kind)
}
