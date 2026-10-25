<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

import type { DictNode } from '@/features/dictionary/types'
import { buildTypeOptions } from '@/features/resource/typeOptions'
import type { ArchiveChildInput, DictOption, ScanChildOption } from '../types'

interface ChildTableHandle {
  clearSelection: () => void
  toggleRowSelection: (row: unknown, selected?: boolean) => void
}

const props = defineProps<{
  options: ScanChildOption[]
  typeTree: DictNode[]
  parentTypeId: number | null
  authorOptions: DictOption[]
  childData: Record<string, ArchiveChildInput>
  modelValue: string[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string[]]
  patch: [name: string, patch: Partial<ArchiveChildInput>]
}>()

const table = ref<ChildTableHandle | null>(null)
let syncing = false

const typeOptions = computed(() =>
  buildTypeOptions({
    roots: props.typeTree,
    child: true,
    parentTypeId: props.parentTypeId,
    currentId: null,
    currentLabel: null,
  }),
)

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

function onType(name: string, value: unknown) {
  emit('patch', name, { type_id: typeof value === 'number' ? value : null })
}

function onAuthor(name: string, value: unknown) {
  emit('patch', name, { author_id: typeof value === 'number' ? value : null })
}
</script>

<template>
  <el-table
    ref="table"
    :data="options"
    max-height="260"
    row-key="path"
    @selection-change="onSelectionChange"
  >
    <el-table-column type="selection" width="44" />
    <el-table-column prop="name" label="名称" min-width="170" />
    <el-table-column label="标题" min-width="180">
      <template #default="{ row }">
        <el-input
          size="small"
          :model-value="childData[row.name]?.title ?? ''"
          :placeholder="row.name"
          @update:model-value="emit('patch', row.name, { title: $event })"
        />
      </template>
    </el-table-column>
    <el-table-column label="类型" width="160">
      <template #default="{ row }">
        <el-select
          size="small"
          clearable
          filterable
          placeholder="继承上级"
          :model-value="childData[row.name]?.type_id ?? null"
          @update:model-value="onType(row.name, $event)"
        >
          <el-option
            v-for="option in typeOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
      </template>
    </el-table-column>
    <el-table-column label="作者" width="150">
      <template #default="{ row }">
        <el-select
          size="small"
          clearable
          filterable
          placeholder="继承上级"
          :model-value="childData[row.name]?.author_id ?? null"
          @update:model-value="onAuthor(row.name, $event)"
        >
          <el-option
            v-for="option in authorOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
      </template>
    </el-table-column>
    <el-table-column label="形态" width="72">
      <template #default="{ row }">{{ row.is_dir ? '目录' : '文件' }}</template>
    </el-table-column>
  </el-table>
</template>
