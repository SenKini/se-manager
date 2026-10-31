<script setup lang="ts">
import type { SortChange } from '@/lib/tableSort'

import type { Author } from '../types'

defineProps<{ items: Author[] }>()

const emit = defineEmits<{
  'selection-change': [rows: Author[]]
  'sort-change': [payload: SortChange]
  edit: [row: Author]
  remove: [row: Author]
}>()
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
    <el-table-column label="作者名称" prop="name" sortable="custom" min-width="200">
      <template #default="{ row }">
        <span class="t1">{{ row.name }}</span>
      </template>
    </el-table-column>
    <el-table-column label="作者类型" width="220">
      <template #default="{ row }">
        <span v-if="row.types.length === 0" class="dim">—</span>
        <el-tag
          v-for="type in row.types"
          :key="type.id"
          class="type-tag"
          size="small"
          effect="plain"
        >
          {{ type.label }}
        </el-tag>
      </template>
    </el-table-column>
    <el-table-column label="收藏状态" prop="favorite_status" sortable="custom" width="120">
      <template #default="{ row }">{{ row.favorite_status_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="截至日期" prop="deadline" sortable="custom" width="130">
      <template #default="{ row }"
        ><span class="dt">{{ row.deadline ?? '—' }}</span></template
      >
    </el-table-column>
    <el-table-column label="备注" prop="remark" sortable="custom" min-width="160">
      <template #default="{ row }">{{ row.remark ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="操作" width="130" fixed="right" align="right">
      <template #default="{ row }">
        <el-button link type="primary" @click="emit('edit', row)">编辑</el-button>
        <el-button link type="danger" @click="emit('remove', row)">删除</el-button>
      </template>
    </el-table-column>
    <template #empty>还没有作者，点右上角「新增作者」开始。</template>
  </el-table>
</template>

<style scoped>
.type-tag {
  margin-right: 4px;
}
</style>
