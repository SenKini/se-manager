export interface Resource {
  id: number
  code: string
  title: string
  alias: string | null
  cover_path: string | null
  type_id: number | null
  type_key: string | null
  type_label: string | null
  author_id: number | null
  author_name: string | null
  correction_id: number | null
  correction_label: string | null
  date: string | null
  file_path: string | null
  file_type_id: number | null
  remark: string | null
}

export interface ResourcePage {
  items: Resource[]
  total: number
  page: number
  size: number
}

export interface ResourceTypeOption {
  id: number
  key: string
  label: string
}

export interface FieldDefinition {
  id: number
  key: string
  label: string
  type: string
  sort_order: number
}

export interface ResourceInput {
  title: string
  type_id?: number | null
  alias?: string | null
  cover_path?: string | null
  author_id?: number | null
  correction_id?: number | null
  date?: string | null
  file_path?: string | null
  remark?: string | null
}

export interface ResourceListParams {
  page?: number
  size?: number
  type_id?: number
  keyword?: string
}
