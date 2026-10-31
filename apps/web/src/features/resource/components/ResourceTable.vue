<script setup lang="ts">
import type { SortChange } from '@/lib/tableSort'

import { FILE_TYPE_FILE } from '../fileTypes'
import type { Resource } from '../types'

defineProps<{
  items: Resource[]
  /** 拥有二级类型的资源类型 id 集合；命中时才展示「二级」入口。 */
  childTypeIds: Set<number>
}>()

const emit = defineEmits<{
  (event: 'selection-change', rows: Resource[]): void
  (event: 'open', row: Resource): void
  (event: 'edit', id: number): void
  (event: 'children', id: number): void
  (event: 'remove', row: Resource): void
  (event: 'sort-change', payload: SortChange): void
}>()
</script>

<template>
  <el-table
    :data="items"
    height="100%"
    row-key="id"
    @selection-change="emit('selection-change', $event)"
    @sort-change="emit('sort-change', $event)"
  >
    <el-table-column type="selection" width="44" />
    <el-table-column label="编号" prop="code" sortable="custom" width="140">
      <template #default="{ row }"
        ><span class="code">{{ row.code }}</span></template
      >
    </el-table-column>
    <el-table-column label="标题 / 别名" prop="title" sortable="custom" min-width="200">
      <template #default="{ row }">
        <div class="t1">{{ row.title }}</div>
        <div v-if="row.alias" class="t2">{{ row.alias }}</div>
      </template>
    </el-table-column>
    <el-table-column label="类型" prop="type" sortable="custom" width="96">
      <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="作者" prop="author" sortable="custom" width="120">
      <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="修正" prop="correction" sortable="custom" width="100">
      <template #default="{ row }">{{ row.correction_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="日期" prop="date" sortable="custom" width="110">
      <template #default="{ row }"
        ><span class="dt">{{ row.date ?? '—' }}</span></template
      >
    </el-table-column>
    <el-table-column label="操作" width="200" fixed="right" align="right">
      <template #default="{ row }">
        <el-button link type="primary" @click="emit('open', row)">打开</el-button>
        <el-button link type="primary" @click="emit('edit', row.id)">编辑</el-button>
        <!-- 两个条件都要满足：类型下有二级类型，且父级本身不是单个文件（R-014）。 -->
        <el-button
          v-if="childTypeIds.has(row.type_id) && row.file_type_id !== FILE_TYPE_FILE"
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
