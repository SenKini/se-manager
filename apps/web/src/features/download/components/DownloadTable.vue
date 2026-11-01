<script setup lang="ts">
import type { SortChange } from '@/lib/tableSort'

import { STATUS_ARCHIVED, STATUS_DOWNLOADED, STATUS_PENDING } from '../types'
import type { DownloadRecord } from '../types'

defineProps<{
  items: DownloadRecord[]
  loading: boolean
}>()

const emit = defineEmits<{
  edit: [row: DownloadRecord]
  archive: [row: DownloadRecord]
  remove: [row: DownloadRecord]
  'selection-change': [rows: DownloadRecord[]]
  'sort-change': [payload: SortChange]
}>()

const TAG_TYPES: Record<number, 'info' | 'warning' | 'success'> = {
  [STATUS_PENDING]: 'info',
  [STATUS_DOWNLOADED]: 'warning',
  [STATUS_ARCHIVED]: 'success',
}
</script>

<template>
  <el-table
    v-auto-fit-columns
    v-loading="loading"
    :data="items"
    height="100%"
    row-key="id"
    @selection-change="emit('selection-change', $event)"
    @sort-change="emit('sort-change', $event)"
  >
    <el-table-column type="selection" width="44" />
    <el-table-column label="链接" prop="url" sortable="custom" min-width="200">
      <template #default="{ row }"
        ><span class="t1">{{ row.url }}</span></template
      >
    </el-table-column>
    <el-table-column label="作者" prop="author" sortable="custom" width="110">
      <template #default="{ row }">{{ row.author ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="类型" prop="type" sortable="custom" width="88">
      <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
    </el-table-column>
    <el-table-column label="日期" prop="date" sortable="custom" width="104">
      <template #default="{ row }"
        ><span class="dt">{{ row.date ?? '—' }}</span></template
      >
    </el-table-column>
    <el-table-column label="解压码" prop="unzip_code" width="88">
      <template #default="{ row }">
        <span v-if="row.unzip_code" class="t2">{{ row.unzip_code }}</span>
        <span v-else class="dim">—</span>
      </template>
    </el-table-column>
    <el-table-column label="提取码" prop="extraction_code" width="88">
      <template #default="{ row }">
        <span v-if="row.extraction_code" class="t2">{{ row.extraction_code }}</span>
        <span v-else class="dim">—</span>
      </template>
    </el-table-column>
    <el-table-column label="状态" prop="status" sortable="custom" width="96">
      <template #default="{ row }">
        <el-tag :type="TAG_TYPES[row.download_status_id] ?? 'info'" size="small" effect="plain">
          {{ row.status_label ?? row.download_status_id }}
        </el-tag>
      </template>
    </el-table-column>
    <el-table-column label="备注" prop="remark" min-width="140">
      <template #default="{ row }">
        <span v-if="row.remark" class="t2">{{ row.remark }}</span>
        <span v-else class="dim">—</span>
      </template>
    </el-table-column>
    <el-table-column label="已下载路径" prop="path" sortable="custom" min-width="160">
      <template #default="{ row }">
        <span v-if="row.path" class="t2">{{ row.path }}</span>
        <span v-else class="dim">—</span>
      </template>
    </el-table-column>
    <el-table-column label="操作" width="160" fixed="right" align="right">
      <template #default="{ row }">
        <el-button
          v-if="row.download_status_id === STATUS_ARCHIVED"
          link
          disabled
          data-test="row-readonly"
        >
          只读
        </el-button>
        <el-button v-else link type="primary" @click="emit('edit', row)">编辑</el-button>
        <el-button
          v-if="row.download_status_id === STATUS_DOWNLOADED"
          link
          type="primary"
          @click="emit('archive', row)"
        >
          标记已归档
        </el-button>
        <el-button link type="danger" @click="emit('remove', row)">删除</el-button>
      </template>
    </el-table-column>
    <template #empty>还没有下载记录，点右上角「新增记录」开始。</template>
  </el-table>
</template>
