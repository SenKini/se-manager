export type FieldType = 'text' | 'date' | 'number'

export interface FieldDefinition {
  id: number
  type_id: number
  key: string
  label: string
  type: FieldType
  sort_order: number
  value_count: number
}

export interface FieldGroup {
  id: number
  key: string
  label: string
  parent_id: number | null
  field_count: number
}

export interface FieldInput {
  type_id: number
  key: string
  label?: string | null
  type?: FieldType
  sort_order?: number | null
}

export interface FieldUpdate {
  key?: string
  label?: string | null
  type?: FieldType
  sort_order?: number | null
}

export interface FieldTypeConflict {
  resource_id: number
  resource_code: string
  title: string
  value: string
}
