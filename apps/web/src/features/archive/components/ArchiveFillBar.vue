<script setup lang="ts">
import type { ArchiveMode, DictOption } from '../types'

defineProps<{
  selectedCount: number
  typeOptions: DictOption[]
  authorOptions: DictOption[]
  fillType: number | null
  fillAuthor: number | null
  mode: ArchiveMode
}>()

const emit = defineEmits<{
  'update:fillType': [value: number | null]
  'update:fillAuthor': [value: number | null]
  'update:mode': [value: ArchiveMode]
  apply: []
}>()
</script>

<template>
  <div class="fillbar">
    <el-radio-group
      :model-value="mode"
      class="mode"
      @update:model-value="emit('update:mode', $event as ArchiveMode)"
    >
      <el-radio-button value="incremental">增量归档</el-radio-button>
      <el-radio-button value="replace">覆盖作者资源</el-radio-button>
    </el-radio-group>
    <span class="dim">批量填写已选 {{ selectedCount }} 条</span>
    <el-select
      :model-value="fillType"
      clearable
      placeholder="类型"
      class="w150"
      @update:model-value="emit('update:fillType', $event as number | null)"
    >
      <el-option
        v-for="option in typeOptions"
        :key="option.id"
        :label="option.label"
        :value="option.id"
      />
    </el-select>
    <el-select
      :model-value="fillAuthor"
      clearable
      filterable
      placeholder="作者"
      class="w180"
      @update:model-value="emit('update:fillAuthor', $event as number | null)"
    >
      <el-option
        v-for="option in authorOptions"
        :key="option.id"
        :label="option.label"
        :value="option.id"
      />
    </el-select>
    <el-button :disabled="selectedCount === 0" @click="emit('apply')">应用到已选</el-button>
    <span class="dim right">编号在归档时按类型自动分配</span>
  </div>
</template>

<style scoped>
.fillbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border: 1px solid var(--line-soft);
  background: var(--surface);
}

.mode {
  margin-right: 4px;
}

.w150 {
  width: 150px;
}

.w180 {
  width: 180px;
}

.right {
  margin-left: auto;
}

.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
