/** 字典大类固定 id（0002_seed.sql）。 */
export const DOWNLOAD_STATUS_ROOT_ID = 1
export const RESOURCE_TYPE_ROOT_ID = 2
export const RESOURCE_CORRECTION_ROOT_ID = 5
export const FAVORITE_STATUS_ROOT_ID = 6

/** 字典树层级：大类 → 字典项 → 二级项（最多三级），与后端 DEPTH_ROOT/DEPTH_ITEM/DEPTH_SUB 对齐。 */
export const DICT_DEPTH_ROOT = 1
export const DICT_DEPTH_ITEM = 2
export const DICT_DEPTH_SUB = 3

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
