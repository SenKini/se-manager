export const CONFIG_TYPE_ROOT_ID = 4

export interface DirConfig {
  id: number
  path: string
  type_id: number | null
  type_label: string | null
  is_main: boolean
}

export interface ConfigInput {
  path: string
  type_id: number
  is_main?: boolean
}

export interface ConfigListParams {
  keyword?: string
  type_id?: number
  page?: number
  size?: number
}

export interface ConfigPage {
  items: DirConfig[]
  total: number
  page: number
  size: number
}

export interface ConfigStats {
  type_id: number | null
  type_label: string | null
  total: number
  main_total: number
}

export interface PathState {
  path: string
  absolute: boolean
  exists: boolean
  writable: boolean
  creatable: boolean
  reason: string
  created?: boolean
}

export interface ConfigSkippedItem {
  id: number
  path: string
  reason: string
}

export interface ConfigDeleteResult {
  deleted: number[]
  skipped: ConfigSkippedItem[]
}
