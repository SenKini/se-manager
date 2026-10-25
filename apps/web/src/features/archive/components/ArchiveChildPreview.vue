<script setup lang="ts">
import type { DictNode } from '@/features/dictionary/types'
import { defaultChildTypeId, typeLabelOf } from '@/features/resource/typeOptions'
import type { ArchiveBatchItem, ArchiveChildInput, DictOption } from '../types'

const props = defineProps<{
  item: ArchiveBatchItem
  typeTree: DictNode[]
  authorOptions: DictOption[]
  childCodes: Record<string, string>
}>()

function childType(child: ArchiveChildInput): string {
  return typeLabelOf(
    props.typeTree,
    child.type_id ?? defaultChildTypeId(props.typeTree, props.item.type_id ?? null),
  )
}

function author(authorId: number | null | undefined): string {
  if (authorId === null || authorId === undefined) return '—'
  return props.authorOptions.find((option) => option.id === authorId)?.label ?? '—'
}

function code(child: ArchiveChildInput): string {
  return props.childCodes[props.item.key + '#' + child.name] ?? '保存时生成'
}
</script>

<template>
  <div class="child-wrap">
    <el-table :data="item.children ?? []" size="small" row-key="name" class="child-table">
      <el-table-column label="编号" width="160">
        <template #default="{ row }"
          ><span class="code">{{ code(row) }}</span></template
        >
      </el-table-column>
      <el-table-column label="标题" min-width="220">
        <template #default="{ row }">{{ row.title || row.name }}</template>
      </el-table-column>
      <el-table-column label="类型" width="130">
        <template #default="{ row }">{{ childType(row) }}</template>
      </el-table-column>
      <el-table-column label="作者" width="150">
        <template #default="{ row }">{{ author(row.author_id ?? item.author_id) }}</template>
      </el-table-column>
      <el-table-column label="日期" width="110">
        <template #default="{ row }">
          <span class="dt">{{ row.date ?? item.date ?? '—' }}</span>
        </template>
      </el-table-column>
      <template #empty>没有勾选二级条目</template>
    </el-table>
  </div>
</template>

<style scoped>
.child-wrap {
  padding: 4px 24px 8px 72px;
  background: var(--app);
}

.child-table {
  background: var(--surface);
}
</style>
