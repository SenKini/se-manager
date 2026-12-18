<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'

import type { DictNode } from '@/features/dictionary/types'
import { typeLabelOf } from '@/features/resource/typeOptions'

import ArchiveChildPreview from './ArchiveChildPreview.vue'
import type { ArchiveBatchItem, DictOption } from '../types'

const props = defineProps<{
  items: ArchiveBatchItem[]
  codes: Record<string, string>
  childCodes: Record<string, string>
  typeTree: DictNode[]
  authorOptions: DictOption[]
  correctionOptions: DictOption[]
  /** 上一次归档失败的条目 key：行内给「失败」标记与「移除」入口（R-030）。 */
  failedKeys?: string[]
  /** 本次预检失败原因（key → 原因）：直接标在对应行上。 */
  precheckErrors?: Record<string, string>
}>()

const emit = defineEmits<{
  'selection-change': [rows: ArchiveBatchItem[]]
  edit: [item: ArchiveBatchItem]
  'edit-child': [item: ArchiveBatchItem, childName: string]
  remove: [key: string]
}>()

const failed = computed(() => new Set(props.failedKeys ?? []))
const isFailed = (key: string) => failed.value.has(key)
const precheckError = (key: string) => props.precheckErrors?.[key] ?? ''

interface TableHandle {
  clearSelection: () => void
  toggleRowSelection: (row: unknown, selected?: boolean) => void
}

const table = ref<TableHandle | null>(null)
let syncing = false

/** 由父级重新勾选指定行（预检失败重试 / 执行失败后自动保留失败项）。 */
async function setSelection(keys: string[]) {
  await nextTick()
  if (table.value === null) return
  syncing = true
  table.value.clearSelection()
  const wanted = new Set(keys)
  for (const row of props.items) {
    if (wanted.has(row.key)) table.value.toggleRowSelection(row, true)
  }
  await nextTick()
  syncing = false
}

/** 只响应用户勾选：数据替换时 Element Plus 的内部清空也会发 selection-change，不能覆盖父级选择。 */
function onUserSelection(rows: ArchiveBatchItem[]) {
  if (syncing) return
  emit('selection-change', rows)
}

defineExpose({ setSelection })

const itemTypeLabel = (value: number | null) => typeLabelOf(props.typeTree, value)
const authorLabel = (value: number | null) =>
  value === null ? '—' : (props.authorOptions.find((item) => item.id === value)?.label ?? '—')
const correctionLabel = (value: number | null | undefined) =>
  value === null || value === undefined
    ? '—'
    : (props.correctionOptions.find((item) => item.id === value)?.label ?? '—')
</script>

<template>
  <div class="tablewrap">
    <el-table
      ref="table"
      v-auto-fit-columns
      :data="items"
      height="100%"
      row-key="key"
      :tree-props="{ children: '__no_children__' }"
      @select="onUserSelection"
      @select-all="onUserSelection"
    >
      <el-table-column type="selection" width="44" />
      <el-table-column type="expand" width="40">
        <template #default="{ row }">
          <ArchiveChildPreview
            :item="row"
            :type-tree="typeTree"
            :author-options="authorOptions"
            :child-codes="childCodes"
            @edit="emit('edit-child', row, $event.name)"
          />
        </template>
      </el-table-column>
      <el-table-column label="编号" width="150">
        <template #default="{ row }">
          <span class="code">{{ codes[row.key] ?? '保存时生成' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="标题 / 别名" min-width="200">
        <template #default="{ row }">
          <div class="t1">{{ row.title ?? '（未命名）' }}</div>
          <div v-if="row.alias" class="t2">{{ row.alias }}</div>
          <div v-if="precheckError(row.key)" class="t-err" data-test="row-error">
            {{ precheckError(row.key) }}
          </div>
        </template>
      </el-table-column>
      <el-table-column label="类型" width="100">
        <template #default="{ row }">{{ itemTypeLabel(row.type_id) }}</template>
      </el-table-column>
      <el-table-column label="作者" width="110">
        <template #default="{ row }">{{ authorLabel(row.author_id) }}</template>
      </el-table-column>
      <el-table-column label="修正" width="90">
        <template #default="{ row }">{{ correctionLabel(row.correction_id) }}</template>
      </el-table-column>
      <el-table-column label="日期" width="100">
        <template #default="{ row }"
          ><span class="dt">{{ row.date ?? '—' }}</span></template
        >
      </el-table-column>
      <el-table-column label="二级" width="64">
        <template #default="{ row }">{{ row.children?.length ?? 0 }}</template>
      </el-table-column>
      <el-table-column label="操作" width="170" fixed="right" align="right">
        <template #default="{ row }">
          <el-tag v-if="precheckError(row.key)" type="danger" size="small" data-test="precheck-tag">
            预检失败
          </el-tag>
          <el-tag v-else-if="isFailed(row.key)" type="danger" size="small">失败</el-tag>
          <el-button link type="primary" data-test="edit-item" @click="emit('edit', row)">
            编辑
          </el-button>
          <el-button
            v-if="isFailed(row.key) || precheckError(row.key)"
            link
            type="danger"
            data-test="remove-item"
            @click="emit('remove', row.key)"
          >
            移除
          </el-button>
        </template>
      </el-table-column>
      <template #empty>没有符合筛选条件的条目</template>
    </el-table>
  </div>
</template>

<style scoped>
.t-err {
  margin-top: 2px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--clay);
}
</style>
