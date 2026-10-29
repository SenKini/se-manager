<script setup lang="ts">
import type { Resource } from '../types'

defineProps<{ items: Resource[] }>()

const emit = defineEmits<{
  (event: 'selection-change', rows: Resource[]): void
  (event: 'open', row: Resource): void
  (event: 'edit', id: number): void
  (event: 'remove', row: Resource): void
}>()
</script>

<template>
  <el-table
    :data="items"
    height="100%"
    row-key="id"
    @selection-change="emit('selection-change', $event)"
  >
    <el-table-column type="selection" width="44" />
    <el-table-column label="编号" width="150">
      <template #default="{ row }"
        ><span class="code">{{ row.code }}</span></template
      >
    </el-table-column>
    <el-table-column label="标题" min-width="200">
      <template #default="{ row }">
        <div class="t1">{{ row.title }}</div>
        <div v-if="row.alias" class="t2">{{ row.alias }}</div>
      </template>
    </el-table-column>
    <el-table-column label="类型" width="130">
      <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="作者" width="120">
      <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="日期" width="110">
      <template #default="{ row }"
        ><span class="dt">{{ row.date ?? '—' }}</span></template
      >
    </el-table-column>
    <el-table-column label="文件路径" min-width="180">
      <template #default="{ row }"
        ><span class="path">{{ row.file_path ?? '—' }}</span></template
      >
    </el-table-column>
    <el-table-column label="操作" width="190" fixed="right" align="right">
      <template #default="{ row }">
        <el-button link type="primary" @click="emit('open', row)">打开</el-button>
        <el-button link type="primary" @click="emit('edit', row.id)">编辑</el-button>
        <el-button link type="danger" @click="emit('remove', row)">删除</el-button>
      </template>
    </el-table-column>
    <template #empty>这个一级资源还没有二级条目，点右上角「新增二级」添加。</template>
  </el-table>
</template>

<style scoped>
.path {
  color: var(--ink-2);
  font-family: var(--mono);
  font-size: 12px;
  word-break: break-all;
}
</style>
