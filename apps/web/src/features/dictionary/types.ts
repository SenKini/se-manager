export interface DictNode {
  id: number
  parent_id: number | null
  key: string | null
  value: string | null
  label: string
  depth: number
  builtin: boolean
  children: DictNode[]
}

export interface DictTree {
  count: number
  roots: DictNode[]
}

export interface DictItemInput {
  parent_id: number
  key?: string | null
  value?: string | null
  label: string
}

export interface DictItemUpdate {
  key?: string | null
  value?: string | null
  label?: string
}

export interface SkippedItem {
  id: number
  label: string
  reason: string
}

export interface DeleteResult {
  deleted: number[]
  skipped: SkippedItem[]
}
