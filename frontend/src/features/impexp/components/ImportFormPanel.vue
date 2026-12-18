<script setup lang="ts">
import { computed, ref } from 'vue'

import { KIND_OPTIONS, formatSize } from '../api'
import type { ImportKind, ImportMode } from '../types'

const kind = defineModel<ImportKind>('kind', { required: true })
const mode = defineModel<ImportMode>('mode', { required: true })
const props = defineProps<{ file: File | null; preflighting: boolean }>()
const input = ref<HTMLInputElement | null>(null)
const dragging = ref(false)
const emit = defineEmits<{
  (event: 'file', value: File | null): void
  (event: 'clear'): void
  (event: 'preflight'): void
  (event: 'template'): void
}>()

const KIND_NAMES: Record<ImportKind, string> = {
  resource: '资源',
  download: '下载记录',
  author: '作者',
}

const modeHint = computed(() =>
  mode.value === 'incremental'
    ? '增量：已存在的记录更新、不存在的记录新增，不删除任何记录；更新行的留空字段会被清空。'
    : '覆盖：文件视为全集，文件中缺失的记录会被删除（磁盘文件不动），执行前自动备份数据库；更新行的留空字段会被清空。',
)
const templateName = computed(() => KIND_NAMES[kind.value] + '导入模板.xlsx')

function choose() {
  input.value?.click()
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const selected = input.files?.[0]
  emit('file', selected ?? null)
  input.value = ''
}

function onDrop(event: DragEvent) {
  dragging.value = false
  const dropped = event.dataTransfer?.files?.[0]
  if (dropped) emit('file', dropped)
}
</script>

<template>
  <div
    class="panel"
    :class="{ dragging }"
    data-test="drop-zone"
    @dragover.prevent="dragging = true"
    @dragleave="dragging = false"
    @drop.prevent="onDrop"
  >
    <div class="row">
      <span class="lbl">导入对象</span>
      <el-radio-group v-model="kind">
        <el-radio-button v-for="option in KIND_OPTIONS" :key="option.value" :value="option.value">
          {{ option.label }}
        </el-radio-button>
      </el-radio-group>
    </div>

    <div class="row">
      <span class="lbl">导入模板</span>
      <span class="tname">{{ templateName }}</span>
      <el-button link type="primary" @click="emit('template')">下载模板</el-button>
      <span class="hint">必填列表头带 *，扩展列写成「扩展:字段名」</span>
    </div>

    <div class="row">
      <span class="lbl">选择文件</span>
      <input
        ref="input"
        class="file"
        type="file"
        accept=".xlsx"
        data-test="file"
        @change="onFileChange"
      />
      <el-button data-test="choose-file" @click="choose">选择文件</el-button>
      <span v-if="props.file" class="tname">{{ props.file.name }}</span>
      <span v-if="props.file" class="dmeta">{{ formatSize(props.file.size) }}</span>
      <el-button v-if="props.file" link @click="emit('clear')">清空</el-button>
      <span v-else class="hint">支持 .xlsx，也可直接拖入本区域</span>
    </div>

    <div class="row">
      <span class="lbl">导入模式</span>
      <el-radio-group v-model="mode">
        <el-radio-button value="incremental">增量</el-radio-button>
        <el-radio-button value="overwrite">覆盖</el-radio-button>
      </el-radio-group>
      <el-button
        data-test="preflight"
        :loading="props.preflighting"
        :disabled="!props.file"
        @click="emit('preflight')"
      >
        预检
      </el-button>
    </div>
    <p class="mode-hint">{{ modeHint }}</p>
  </div>
</template>

<style scoped>
.panel {
  padding: 4px 20px 16px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
}

.panel.dragging {
  border-color: var(--clay);
}

.row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid var(--line-soft);
}

.row:last-of-type {
  border-bottom: 0;
}

.lbl {
  width: 76px;
  font-size: 12px;
  color: var(--mute);
}

.tname {
  font-size: 12.5px;
  color: var(--ink);
}

.dmeta {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--mute);
}

.hint {
  font-size: 11.5px;
  color: var(--mute-2);
}

.mode-hint {
  margin: 12px 0 0;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--mute);
}

.file {
  display: none;
}
</style>
