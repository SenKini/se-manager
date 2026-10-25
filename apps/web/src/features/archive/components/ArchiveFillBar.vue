<script setup lang="ts">
import type { ArchiveMode } from '../types'

defineProps<{
  selectedCount: number
  mode: ArchiveMode
}>()

const emit = defineEmits<{
  'update:mode': [value: ArchiveMode]
  'open-batch': []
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
    <el-button
      :disabled="selectedCount === 0"
      data-test="open-archive-batch"
      @click="emit('open-batch')"
    >
      批量填写{{ selectedCount > 0 ? '（已选 ' + selectedCount + ' 条）' : '' }}
    </el-button>
    <span class="dim">在弹窗里填写类型、作者、修正情况、日期与备注</span>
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

.right {
  margin-left: auto;
}

.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
