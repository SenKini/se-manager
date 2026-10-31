<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

import { formatSize } from '../state'
import type { ScanChildOption } from '../types'

interface ChildTableHandle {
  clearSelection: () => void
  toggleRowSelection: (row: unknown, selected?: boolean) => void
}

const props = defineProps<{
  options: ScanChildOption[]
  modelValue: string[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string[]]
}>()

const table = ref<ChildTableHandle | null>(null)
let syncing = false

async function syncPicked() {
  await nextTick()
  if (table.value === null) return
  syncing = true
  table.value.clearSelection()
  const names = new Set(props.modelValue)
  for (const option of props.options) {
    if (names.has(option.name)) table.value.toggleRowSelection(option, true)
  }
  await nextTick()
  syncing = false
}

watch([() => props.modelValue, () => props.options], () => void syncPicked(), { immediate: true })

function onSelectionChange(rows: { name: string }[]) {
  if (syncing) return
  emit(
    'update:modelValue',
    rows.map((row) => row.name),
  )
}
</script>

<template>
  <el-table
    v-auto-fit-columns
    ref="table"
    :data="options"
    max-height="260"
    row-key="path"
    @selection-change="onSelectionChange"
  >
    <el-table-column type="selection" width="44" />
    <el-table-column prop="name" label="名称" min-width="220" />
    <el-table-column label="形态" width="72">
      <template #default="{ row }">{{ row.is_dir ? '目录' : '文件' }}</template>
    </el-table-column>
    <el-table-column label="大小" width="100">
      <template #default="{ row }">{{ row.is_dir ? '—' : formatSize(row.size_bytes) }}</template>
    </el-table-column>
  </el-table>
</template>
