import { api } from '@/api/client'

import type {
  Author,
  AuthorBatchFields,
  AuthorBatchResult,
  AuthorDeletePreview,
  AuthorDeleteResult,
  AuthorInput,
  AuthorListParams,
  AuthorOption,
  AuthorPage,
  AuthorStats,
} from './types'

function query(params: AuthorListParams): string {
  const search = new URLSearchParams()
  if (params.page) search.set('page', String(params.page))
  if (params.size) search.set('size', String(params.size))
  if (params.keyword) search.set('keyword', params.keyword)
  if (params.favorite_status_id) search.set('favorite_status_id', String(params.favorite_status_id))
  if (params.type_id) search.set('type_id', String(params.type_id))
  const text = search.toString()
  return text ? `?${text}` : ''
}

export function listAuthors(params: AuthorListParams = {}): Promise<AuthorPage> {
  return api.get<AuthorPage>(`/authors${query(params)}`)
}

export function fetchAuthorStats(): Promise<AuthorStats> {
  return api.get<AuthorStats>('/authors/stats')
}

export function listAuthorOptions(): Promise<AuthorOption[]> {
  return api.get<AuthorOption[]>('/authors/options')
}

export function getAuthor(id: number): Promise<Author> {
  return api.get<Author>(`/authors/${id}`)
}

export function batchUpdateAuthors(
  ids: number[],
  fields: AuthorBatchFields,
): Promise<AuthorBatchResult> {
  return api.post<AuthorBatchResult>('/authors/batch', { ids, ...fields })
}

export function createAuthor(payload: AuthorInput): Promise<Author> {
  return api.post<Author>('/authors', payload)
}

export function updateAuthor(id: number, payload: Partial<AuthorInput>): Promise<Author> {
  return api.patch<Author>(`/authors/${id}`, payload)
}

export function deleteAuthors(ids: number[]): Promise<AuthorDeleteResult> {
  return api.post<AuthorDeleteResult>('/authors/delete', { ids })
}

export function getAuthorDeletePreview(id: number): Promise<AuthorDeletePreview> {
  return api.get<AuthorDeletePreview>(`/authors/${id}/delete-preview`)
}
