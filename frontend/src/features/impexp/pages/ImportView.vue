<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { triggerDownload } from '@/api/download'
import { fileToBase64 } from '@/api/files'

import { backupFromError, downloadErrorSheet, runImport, runPreflight, templatePath } from '../api'
import ImportFormPanel from '../components/ImportFormPanel.vue'
import ImportReportPanel from '../components/ImportReportPanel.vue'
import ImportResultDialog from '../components/ImportResultDialog.vue'
import type { ImportKind, ImportMode, ImportReport, ImportResult } from '../types'

const router = useRouter()
const kind = ref<ImportKind>('resource')
const mode = ref<ImportMode>('incremental')
const file = ref<File | null>(null)
const report = ref<ImportReport | null>(null)
const result = ref<ImportResult | null>(null)
const resultVisible = ref(false)
const preflighting = ref(false)
const importing = ref(false)
const exportingErrors = ref(false)
const error = ref('')

const canImport = computed(
  () => file.value !== null && report.value !== null && report.value.errors.length === 0,
)
const canExportErrors = computed(
  () => file.value !== null && ((report.value?.errors.length ?? 0) > 0 || error.value !== ''),
)

function fail(cause: unknown) {
  const message = cause instanceof Error ? cause.message : String(cause)
  const backup = backupFromError(cause)
  error.value = backup ? `${message}（已生成备份：${backup}）` : message
}

function downloadTemplate() {
  triggerDownload(templatePath(kind.value))
}

function onFile(selected: File | null) {
  file.value = selected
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
    const content = await fileToBase64(file.value)
    report.value = await runPreflight(kind.value, mode.value, content)
  } catch (cause) {
    report.value = null
    fail(cause)
  } finally {
    preflighting.value = false
  }
}

async function startImport() {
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
    const content = await fileToBase64(file.value)
    result.value = await runImport(kind.value, mode.value, content)
    resultVisible.value = true
    ElMessage.success('导入完成')
    report.value = null
    file.value = null
  } catch (cause) {
    fail(cause)
  } finally {
    importing.value = false
  }
}

async function exportErrorSheet() {
  if (!file.value) return
  const entries = report.value?.errors.length
    ? report.value.errors.map((item) => ({ row: item.row, message: item.message }))
    : [{ row: null, message: error.value || '导入失败' }]
  exportingErrors.value = true
  try {
    const content = await fileToBase64(file.value)
    await downloadErrorSheet(content, entries, 'import_errors.xlsx')
    ElMessage.success('已导出带错误信息的表格，修正后可直接拖回导入面板')
  } catch (cause) {
    fail(cause)
  } finally {
    exportingErrors.value = false
  }
}

function goResources() {
  resultVisible.value = false
  void router.push({ name: 'resources' })
}

watch([kind, mode], () => {
  report.value = null
  error.value = ''
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>导入</h1>
        <p class="sub">先下载模板填写，再选择文件；预检通过后整批写入，预检未通过不写入任何行</p>
      </div>
      <div class="acts">
        <el-button @click="downloadTemplate">下载模板</el-button>
        <el-button
          type="primary"
          data-test="start-import"
          :disabled="!canImport"
          :loading="importing"
          @click="startImport"
        >
          开始导入
        </el-button>
      </div>
    </header>

    <section class="content import">
      <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
      <div v-if="canExportErrors" class="error-export">
        <el-button
          data-test="export-errors"
          :loading="exportingErrors"
          :disabled="preflighting || importing"
          @click="exportErrorSheet"
        >
          导出带错误信息的 xlsx
        </el-button>
        <span class="hint">修正后可直接把文件拖回导入面板重新预检</span>
      </div>
      <ImportFormPanel
        v-model:kind="kind"
        v-model:mode="mode"
        :file="file"
        :preflighting="preflighting"
        @file="onFile"
        @clear="clearFile"
        @preflight="check"
        @template="downloadTemplate"
      />
      <ImportReportPanel v-if="report" :report="report" />
    </section>

    <ImportResultDialog v-model="resultVisible" :result="result" @go="goResources" />
  </AppShell>
</template>

<style scoped>
.import {
  gap: 16px;
  padding: 20px 24px;
  overflow: auto;
}

.error-export {
  display: flex;
  align-items: center;
  gap: 10px;
}

.hint {
  font-size: 11.5px;
  color: var(--mute);
}
</style>
