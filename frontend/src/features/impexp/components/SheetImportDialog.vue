<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ElMessageBox } from 'element-plus'

import { triggerDownload } from '@/api/download'
import { fileToBase64 } from '@/api/files'

import { backupFromError, formatSize, runImport, runPreflight, templatePath } from '../api'
import ImportReportPanel from './ImportReportPanel.vue'
import ImportResultDialog from './ImportResultDialog.vue'
import { KIND_TITLES } from '../types'
import type { ImportKind, ImportMode, ImportReport, ImportResult } from '../types'

const visible = defineModel<boolean>('visible', { required: true })
const props = defineProps<{ kind: ImportKind }>()
const emit = defineEmits<{ imported: [] }>()

const mode = ref<ImportMode>('incremental')
const file = ref<File | null>(null)
const report = ref<ImportReport | null>(null)
const result = ref<ImportResult | null>(null)
const resultVisible = ref(false)
const preflighting = ref(false)
const importing = ref(false)
const error = ref('')
const input = ref<HTMLInputElement | null>(null)

const canImport = computed(
  () =>
    file.value !== null &&
    report.value !== null &&
    report.value.errors.length === 0 &&
    !preflighting.value &&
    !importing.value,
)
const modeHint = computed(() =>
  mode.value === 'incremental'
    ? '增量：已存在的记录更新、不存在的记录新增，不删除任何记录；更新行的留空字段会被清空。'
    : '覆盖：文件视为全集，文件中缺失的记录会被删除（磁盘文件不动），执行前自动备份数据库；更新行的留空字段会被清空。',
)

watch(visible, (open) => {
  if (!open) return
  mode.value = 'incremental'
  file.value = null
  report.value = null
  error.value = ''
})

watch(mode, () => {
  report.value = null
  error.value = ''
})

function fail(cause: unknown) {
  const message = cause instanceof Error ? cause.message : String(cause)
  const backup = backupFromError(cause)
  error.value = backup ? `${message}（已生成备份：${backup}）` : message
}

function choose() {
  input.value?.click()
}

function onFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  file.value = target.files?.[0] ?? null
  target.value = ''
  report.value = null
  error.value = ''
}

function clearFile() {
  file.value = null
  report.value = null
  error.value = ''
}

async function check() {
  if (!file.value) return
  preflighting.value = true
  error.value = ''
  try {
    report.value = await runPreflight(props.kind, mode.value, await fileToBase64(file.value))
  } catch (cause) {
    report.value = null
    fail(cause)
  } finally {
    preflighting.value = false
  }
}

async function start() {
  if (!file.value || !canImport.value) return
  if (mode.value === 'overwrite') {
    try {
      await ElMessageBox.confirm(
        '覆盖模式会把文件视为全集，删除库中文件中缺失的记录（磁盘文件不动；文件里子行对应的父级会保留），执行前自动备份数据库。确定继续？',
        '覆盖导入',
        { type: 'warning', confirmButtonText: '确认导入', cancelButtonText: '取消' },
      )
    } catch {
      return
    }
  }
  importing.value = true
  error.value = ''
  try {
    result.value = await runImport(props.kind, mode.value, await fileToBase64(file.value))
    visible.value = false
    resultVisible.value = true
    emit('imported')
  } catch (cause) {
    fail(cause)
  } finally {
    importing.value = false
  }
}
</script>

<template>
  <el-dialog
    v-model="visible"
    :title="'导入' + KIND_TITLES[kind] + '清单'"
    width="760px"
    :close-on-click-modal="false"
  >
    <p class="lead">
      先下载模板填好，再选择文件；预检通过后整批写入，预检不通过不会写入任何一行。
    </p>

    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />

    <div class="row">
      <span class="lbl">导入模式</span>
      <el-radio-group v-model="mode">
        <el-radio-button value="incremental">增量</el-radio-button>
        <el-radio-button value="overwrite">覆盖</el-radio-button>
      </el-radio-group>
    </div>
    <p class="mode-hint">{{ modeHint }}</p>

    <div class="row">
      <span class="lbl">选择文件</span>
      <input
        ref="input"
        class="file"
        type="file"
        accept=".xlsx"
        data-test="import-file"
        @change="onFileChange"
      />
      <el-button data-test="import-choose-file" @click="choose">选择文件</el-button>
      <span v-if="file" class="tname">{{ file.name }}</span>
      <span v-if="file" class="dmeta">{{ formatSize(file.size) }}</span>
      <el-button v-if="file" link @click="clearFile">清空</el-button>
      <span v-else class="hint">支持 .xlsx</span>
    </div>

    <ImportReportPanel v-if="report" class="report" :report="report" />

    <template #footer>
      <div class="foot">
        <el-button @click="triggerDownload(templatePath(kind))">下载模板</el-button>
        <el-button
          data-test="import-preflight"
          :loading="preflighting"
          :disabled="!file"
          @click="check"
        >
          预检
        </el-button>
        <span class="spacer" />
        <el-button :disabled="importing" @click="visible = false">取消</el-button>
        <el-button
          type="primary"
          data-test="import-start"
          :disabled="!canImport"
          :loading="importing"
          @click="start"
        >
          开始导入
        </el-button>
      </div>
    </template>
  </el-dialog>

  <ImportResultDialog v-model="resultVisible" :result="result" />
</template>

<style scoped>
.lead {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--mute);
}

.error {
  margin-bottom: 10px;
}

.row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-top: 1px solid var(--line-soft);
}

.lbl {
  width: 64px;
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
  margin: 0 0 12px;
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--mute);
}

.report {
  margin-top: 12px;
}

.file {
  display: none;
}

.foot {
  display: flex;
  align-items: center;
  gap: 9px;
}

.spacer {
  flex: 1;
}
</style>
