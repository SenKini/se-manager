import { api } from '@/api/client'

import type { FieldDefinition, FieldGroup, FieldInput, FieldUpdate } from './types'

export function listGroups(): Promise<FieldGroup[]> {
  return api.get<FieldGroup[]>('/fields/groups')
}

export function listFields(typeId: number): Promise<FieldDefinition[]> {
  return api.get<FieldDefinition[]>('/fields?type_id=' + String(typeId))
}

export function createField(payload: FieldInput): Promise<FieldDefinition> {
  return api.post<FieldDefinition>('/fields', payload)
}

export function updateField(id: number, payload: FieldUpdate): Promise<FieldDefinition> {
  return api.patch<FieldDefinition>('/fields/' + String(id), payload)
}

export function deleteFields(ids: number[]): Promise<{ deleted: number[] }> {
  return api.post<{ deleted: number[] }>('/fields/delete', { ids })
}

export const FIELD_TYPE_LABELS: Record<string, string> = {
  text: '文本',
  date: '日期',
  number: '数字',
}
