<script setup lang="ts">
import type { SortChange } from '@/lib/tableSort'
import type { FieldDefinition } from '@/features/field/types'

import { FILE_TYPE_FILE } from '../fileTypes'
import type { Resource } from '../types'

withDefaults(
  defineProps<{
    items: Resource[]
    /** 拥有二级类型的资源类型 id 集合；命中时才展示「二级」入口。 */
    childTypeIds?: Set<number>
    /** 当前分类下要展示的扩展字段列（「全部」分类不传）。 */
    extraFields?: FieldDefinition[]
    /** 一级列表按服务端排序；二级列表是本地数据，列头不提供排序。 */
    sortable?: boolean
  }>(),
  { childTypeIds: () => new Set<number>(), extraFields: () => [], sortable: true },
)

const emit = defineEmits<{
  (event: 'selection-change', rows: Resource[]): void
  (event: 'open', row: Resource): void
  (event: 'edit', id: number): void
  (event: 'children', id: number): void
  (event: 'remove', row: Resource): void
  (event: 'sort-change', payload: SortChange): void
}>()

/** 扩展值按字段 id 取值；没填过就显示占位符，别让空格子看起来像加载失败。 */
function extraText(row: Resource, fieldId: number): string {
  const value = row.extras?.find((item) => item.field_id === fieldId)?.value
  return value === null || value === undefined || value === '' ? '—' : value
}
</script>

<template>
  <el-table
    v-auto-fit-columns
    :data="items"
    height="100%"
    row-key="id"
    @selection-change="emit('selection-change', $event)"
    @sort-change="emit('sort-change', $event)"
  >
    <el-table-column type="selection" width="44" />
    <el-table-column label="编号" prop="code" :sortable="sortable ? 'custom' : false" width="140">
      <template #default="{ row }"
        ><span class="code">{{ row.code }}</span></template
      >
    </el-table-column>
    <el-table-column
      label="标题 / 别名"
      prop="title"
      :sortable="sortable ? 'custom' : false"
      min-width="200"
    >
      <template #default="{ row }">
        <div class="t1">{{ row.title }}</div>
        <div v-if="row.alias" class="t2">{{ row.alias }}</div>
      </template>
    </el-table-column>
    <el-table-column label="类型" prop="type" :sortable="sortable ? 'custom' : false" width="96">
      <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="作者" prop="author" :sortable="sortable ? 'custom' : false" width="120">
      <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
    </el-table-column>
    <el-table-column
      label="修正"
      prop="correction"
      :sortable="sortable ? 'custom' : false"
      width="100"
    >
      <template #default="{ row }">{{ row.correction_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="日期" prop="date" :sortable="sortable ? 'custom' : false" width="110">
      <template #default="{ row }"
        ><span class="dt">{{ row.date ?? '—' }}</span></template
      >
    </el-table-column>
    <el-table-column label="备注" prop="remark" min-width="150">
      <template #default="{ row }">{{ row.remark ?? '—' }}</template>
    </el-table-column>
    <el-table-column
      v-for="field in extraFields"
      :key="'extra-' + field.id"
      :label="field.label"
      min-width="120"
    >
      <template #default="{ row }">
        <span class="ex">{{ extraText(row, field.id) }}</span>
      </template>
    </el-table-column>
    <el-table-column label="操作" width="200" fixed="right" align="right">
      <template #default="{ row }">
        <el-button link type="primary" @click="emit('open', row)">打开</el-button>
        <el-button link type="primary" @click="emit('edit', row.id)">编辑</el-button>
        <!-- 两个条件都要满足：类型下有二级类型，且父级本身不是单个文件（R-014）。 -->
        <el-button
          v-if="childTypeIds.has(row.type_id ?? -1) && row.file_type_id !== FILE_TYPE_FILE"
          link
          type="primary"
          @click="emit('children', row.id)"
        >
          二级
        </el-button>
        <el-button link type="danger" @click="emit('remove', row)">删除</el-button>
      </template>
    </el-table-column>
    <template #empty>还没有资源，点右上角「新增资源」开始。</template>
  </el-table>
</template>

<style scoped>
.ex {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--ink-2);
}
</style>
