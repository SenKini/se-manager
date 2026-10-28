<script setup lang="ts">
import { computed } from 'vue'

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
}>()

const emit = defineEmits<{
  'selection-change': [rows: ArchiveBatchItem[]]
  edit: [item: ArchiveBatchItem]
  'edit-child': [item: ArchiveBatchItem, childName: string]
  remove: [key: string]
}>()

const failed = computed(() => new Set(props.failedKeys ?? []))
const isFailed = (key: string) => failed.value.has(key)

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
      :data="items"
      height="100%"
      row-key="key"
      :tree-props="{ children: '__no_children__' }"
      @selection-change="emit('selection-change', $event)"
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
      <el-table-column label="标题 / 来源路径" min-width="200">
        <template #default="{ row }">
          <div class="t1">{{ row.title ?? '（未命名）' }}</div>
          <div v-if="row.alias" class="t2">{{ row.alias }}</div>
          <div class="t2">{{ row.display_path }}</div>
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
      <el-table-column label="操作" width="150" fixed="right" align="right">
        <template #default="{ row }">
          <el-tag v-if="isFailed(row.key)" type="danger" size="small">失败</el-tag>
          <el-button link type="primary" data-test="edit-item" @click="emit('edit', row)">
            编辑
          </el-button>
          <el-button
            v-if="isFailed(row.key)"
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
