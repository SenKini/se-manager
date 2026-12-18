<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { triggerDownload } from '@/api/download'
import AppShell from '@/components/AppShell.vue'
import { downloadErrorSheet } from '@/features/impexp/api'
import ArchiveBatchDialog from '../components/ArchiveBatchDialog.vue'
import ArchiveChildEditor from '../components/ArchiveChildEditor.vue'
import ArchiveReviewTable from '../components/ArchiveReviewTable.vue'
import ArchiveItemDialog from '../components/ArchiveItemDialog.vue'
import ArchiveResultDialog from '../components/ArchiveResultDialog.vue'
import ArchiveSheetDialog from '../components/ArchiveSheetDialog.vue'
import {
  archiveSheetContent,
  archiveTemplatePath,
  executeArchive,
  exportArchiveSheet,
  importArchiveSheet,
  preflightArchiveSheet,
} from '../api'
import { confirmArchive } from '../confirm'
import { toInput } from '../mapping'
import { mergeSheetItems } from '../sheet'
import { clearBatch, loadBatch, saveBatch, MAX_ARCHIVE_ITEMS } from '../state'
import { pruneItems, removeKeys } from '../useArchiveResult'
import { useArchiveOptions } from '../useArchiveOptions'
import { useArchivePrecheck } from '../useArchivePrecheck'
import { usePreviewCodes } from '../usePreviewCodes'
import { useUnsavedGuard } from '../useUnsavedGuard'
import type {
  ArchiveBatchItem,
  ArchiveFillFields,
  ArchiveMode,
  ArchiveResult,
  ArchiveSheetReport,
} from '../types'

const router = useRouter()
const batch = loadBatch()
const items = ref<ArchiveBatchItem[]>(batch?.items ?? [])
const selected = ref<ArchiveBatchItem[]>([])
interface ReviewTableHandle {
  setSelection: (keys: string[]) => Promise<void> | void
}
const reviewTable = ref<ReviewTableHandle | null>(null)
const precheckErrors = ref<Record<string, string>>({})
const { codes, childCodes, refresh: refreshCodes } = usePreviewCodes()
const archiveCheck = useArchivePrecheck()
const { markDirty, markClean } = useUnsavedGuard()
const {
  typeTree,
  typeOptions,
  authorOptions,
  correctionOptions,
  load: loadArchiveOptions,
} = useArchiveOptions()
const mode = ref<ArchiveMode>('incremental')
const submitted = ref<ArchiveBatchItem[]>([])
const batchVisible = ref(false)
const editing = ref<ArchiveBatchItem | null>(null)
const dialogVisible = ref(false)
const childEditing = ref<ArchiveBatchItem | null>(null)
const childName = ref<string | null>(null)
const childEditingOpen = computed({
  get: () => childName.value !== null,
  set: (value: boolean) => {
    if (!value) childName.value = null
  },
})
const running = ref(false)
const error = ref('')
const result = ref<ArchiveResult | null>(null)
const resultVisible = ref(false)
/** 上一次归档失败的条目：行内给「失败 / 移除」，移完即可重试其余条目（R-030）。 */
const failedKeys = ref<string[]>([])
const sheetInput = ref<HTMLInputElement | null>(null)
const sheetVisible = ref(false)
const sheetFileName = ref('')
const sheetReport = ref<ArchiveSheetReport | null>(null)
const sheetParsing = ref(false)
const sheetImporting = ref(false)
const sheetError = ref('')
let sheetContent = ''
let sheetRequest = 0

/** 提交范围只认显式勾选：空选不等于全部（R-010）。 */
const targets = computed(() => selected.value)
/** 编号预览仍按「有勾选看勾选，否则看全量」给出，方便一眼核对整批编号。 */
const previewRows = computed(() => (selected.value.length > 0 ? selected.value : items.value))
const childTotal = computed(() =>
  items.value.reduce((sum, item) => sum + (item.children?.length ?? 0), 0),
)

async function loadOptions() {
  try {
    await loadArchiveOptions()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function reloadCodes() {
  void refreshCodes(previewRows.value)
}

function selectAllRows() {
  selected.value = [...items.value]
  reloadCodes()
}

function clearRows() {
  selected.value = []
  reloadCodes()
  void reviewTable.value?.setSelection([])
}

/** 按 key 重新勾选表格行并同步勾选状态（供失败重试与编辑后保留勾选）。 */
function selectKeys(keys: string[]) {
  const wanted = new Set(keys)
  selected.value = items.value.filter((row) => wanted.has(row.key))
  reloadCodes()
  void reviewTable.value?.setSelection(selected.value.map((row) => row.key))
}

function syncTableSelection() {
  void reviewTable.value?.setSelection(selected.value.map((row) => row.key))
}

function clearPrecheckErrors(keys: string[]) {
  if (keys.length === 0) return
  const next = { ...precheckErrors.value }
  let changed = false
  for (const key of keys) {
    if (key in next) {
      delete next[key]
      changed = true
    }
  }
  if (!changed) return
  precheckErrors.value = next
  if (Object.keys(next).length === 0 && error.value.startsWith('预检未通过')) error.value = ''
}

function onSelectionChange(rows: ArchiveBatchItem[]) {
  selected.value = rows
  reloadCodes()
}

function applyFill(fields: ArchiveFillFields) {
  if (selected.value.length === 0) return
  const keys = selected.value.map((row) => row.key)
  clearPrecheckErrors(keys)
  selected.value = selected.value.map((row) => ({
    ...row,
    type_id: fields.type_id ?? row.type_id,
    author_id: fields.author_id ?? row.author_id,
    correction_id: fields.correction_id ?? row.correction_id,
    date: fields.date ?? row.date,
    remark: fields.remark ?? row.remark,
  }))
  syncItems(selected.value)
  markDirty()
  reloadCodes()
  syncTableSelection()
}

function syncItems(rows: ArchiveBatchItem[]) {
  const byKey = new Map(rows.map((row) => [row.key, row]))
  items.value = items.value.map((row) => byKey.get(row.key) ?? row)
}

function openEditor(row: ArchiveBatchItem) {
  editing.value = row
  dialogVisible.value = true
}

function saveItem(row: ArchiveBatchItem) {
  clearPrecheckErrors([row.key])
  items.value = items.value.map((item) => (item.key === row.key ? row : item))
  selected.value = selected.value.map((item) => (item.key === row.key ? row : item))
  markDirty()
  reloadCodes()
  syncTableSelection()
}

function openChildEditor(item: ArchiveBatchItem, name: string) {
  childEditing.value = item
  childName.value = name
}

function saveChild(item: ArchiveBatchItem) {
  clearPrecheckErrors([item.key])
  items.value = items.value.map((row) => (row.key === item.key ? item : row))
  selected.value = selected.value.map((row) => (row.key === item.key ? item : row))
  markDirty()
  reloadCodes()
  syncTableSelection()
}

async function submit() {
  if (targets.value.length === 0) return
  if (targets.value.length > MAX_ARCHIVE_ITEMS) {
    error.value = `一次最多归档 ${MAX_ARCHIVE_ITEMS} 条，请分批提交。`
    return
  }
  const rows = targets.value
  if (mode.value === 'replace' && rows.some((row) => !row.author_id)) {
    error.value = '覆盖归档要求每条都选择作者：会先删除该作者名下的全部资源。'
    return
  }
  running.value = true
  error.value = ''
  failedKeys.value = []
  precheckErrors.value = {}
  const payload = rows.map((item) => toInput(item))
  try {
    const preview = await archiveCheck.run(mode.value, payload)
    const issueByKey: Record<string, string> = {}
    for (const issue of preview.issues) {
      const row = rows[issue.index]
      if (row) issueByKey[row.key] = issue.reason
    }
    precheckErrors.value = issueByKey
    if (!preview.ok) {
      error.value = archiveCheck.issues.value.length
        ? '预检未通过：' + archiveCheck.issues.value.join('；')
        : '预检未通过'
      const keep = new Set(selected.value.map((row) => row.key))
      for (const key of Object.keys(issueByKey)) keep.add(key)
      selectKeys([...keep])
      return
    }
    if (!(await confirmArchive(mode.value, rows, preview.replace))) return
    result.value = await executeArchive(payload, mode.value)
    resultVisible.value = true
    submitted.value = rows
    if (result.value.failed === 0) clearBatch()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    running.value = false
  }
}

/** 已成功的条目移出清单、只留失败项，并同步缓存（关闭与跳转两条路径共用）。 */
function finishResult() {
  const outcome = pruneItems(items.value, submitted.value, result.value)
  items.value = outcome.items
  failedKeys.value = outcome.failedKeys
  precheckErrors.value = {}
  submitted.value = []
  // 失败项自动重新勾选：修正后直接点「开始归档」即可重试。
  selectKeys(outcome.failedKeys)
  persist()
  markClean()
  result.value = null
}

/** 写缓存：清单空了就整批清掉，否则存剩下的条目。 */
function persist() {
  if (items.value.length === 0) clearBatch()
  else saveBatch({ items: items.value })
}

function removeItem(key: string) {
  clearPrecheckErrors([key])
  items.value = removeKeys(items.value, [key])
  failedKeys.value = failedKeys.value.filter((item) => item !== key)
  selected.value = selected.value.filter((row) => row.key !== key)
  persist()
  selectKeys(selected.value.map((row) => row.key))
}

function openSheetPicker() {
  sheetInput.value?.click()
}

async function onSheetFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  await loadSheetFile(file ?? null)
}

async function loadSheetFile(file: File | null) {
  if (!file) return
  const request = ++sheetRequest
  sheetFileName.value = file.name
  sheetVisible.value = true
  sheetReport.value = null
  sheetError.value = ''
  sheetParsing.value = true
  sheetContent = ''
  try {
    const content = await archiveSheetContent(file)
    if (request !== sheetRequest) return
    sheetContent = content
    const report = await preflightArchiveSheet(content)
    if (request !== sheetRequest) return
    sheetReport.value = report
  } catch (cause) {
    if (request === sheetRequest) {
      sheetError.value = cause instanceof Error ? cause.message : String(cause)
    }
  } finally {
    if (request === sheetRequest) sheetParsing.value = false
  }
}

async function applySheet() {
  if (!sheetReport.value || sheetReport.value.errors.length > 0) return
  sheetImporting.value = true
  sheetError.value = ''
  try {
    const data = await importArchiveSheet(sheetContent)
    items.value = mergeSheetItems(items.value, data.items)
    selected.value = []
    failedKeys.value = []
    persist()
    markDirty()
    reloadCodes()
    sheetVisible.value = false
    ElMessage.success(`已读入 ${data.items.length} 条一级清单`)
  } catch (cause) {
    sheetError.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    sheetImporting.value = false
  }
}

async function exportSheetErrors() {
  if (!sheetContent) return
  const errors = sheetReport.value?.errors.length
    ? sheetReport.value.errors.map((item) => ({ row: item.row, message: item.message }))
    : [{ row: null, message: sheetError.value || '导入失败' }]
  try {
    await downloadErrorSheet(sheetContent, errors, 'archive_errors.xlsx')
    ElMessage.success('已导出带错误信息的表格，修正后可直接拖回')
  } catch (cause) {
    sheetError.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function exportSheet() {
  if (items.value.length === 0) return
  if (items.value.length > MAX_ARCHIVE_ITEMS) {
    error.value = `一次最多导出 ${MAX_ARCHIVE_ITEMS} 条，请分批处理。`
    return
  }
  try {
    await exportArchiveSheet(items.value.map(toInput))
    ElMessage.success('清单已导出')
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function downloadSheetTemplate() {
  triggerDownload(archiveTemplatePath())
}

/** 模板、导入、导出共用头部一个下拉按钮，避免三个平级按钮占满操作区。 */
function onSheetCommand(command: 'template' | 'import' | 'export') {
  if (command === 'template') downloadSheetTemplate()
  else if (command === 'import') openSheetPicker()
  else void exportSheet()
}

const backToScan = () => router.push({ name: 'archive-scan' })

function goResources() {
  finishResult()
  resultVisible.value = false
  void router.push({ name: 'resources' })
}

onMounted(() => {
  void loadOptions()
  reloadCodes()
})
</script>

<template>
  <AppShell>
    <input
      ref="sheetInput"
      class="sheet-file"
      type="file"
      accept=".xlsx"
      data-test="archive-sheet-file"
      @change="onSheetFile"
    />
    <header class="top">
      <div class="titles">
        <h1>归档 · 确认清单</h1>
        <p class="sub">来自目录扫描 · 一级 {{ items.length }} 条 · 二级 {{ childTotal }} 条</p>
      </div>
      <div class="acts">
        <el-radio-group v-model="mode" class="seg" size="small">
          <el-radio-button value="incremental">增量归档</el-radio-button>
          <el-radio-button value="replace">覆盖作者资源</el-radio-button>
        </el-radio-group>
        <el-button data-test="back-scan" @click="backToScan">返回扫描</el-button>
        <el-dropdown trigger="click" @command="onSheetCommand">
          <el-button data-test="archive-sheet-menu" :disabled="running">
            清单<span class="caret" />
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="template" data-test="archive-sheet-template">
                下载模板
              </el-dropdown-item>
              <el-dropdown-item command="import" data-test="archive-sheet-import">
                导入清单
              </el-dropdown-item>
              <el-dropdown-item
                command="export"
                data-test="archive-sheet-export"
                :disabled="items.length === 0"
              >
                导出清单
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button
          type="primary"
          data-test="execute-archive"
          :loading="running"
          :disabled="targets.length === 0"
          @click="submit"
        >
          开始归档（{{ targets.length }} 条）
        </el-button>
      </div>
    </header>

    <section class="content">
      <el-alert
        v-if="error"
        class="error"
        :title="error"
        type="error"
        :closable="false"
        show-icon
      />
      <el-alert
        v-if="mode === 'replace'"
        class="warn"
        type="warning"
        :closable="false"
        show-icon
        title="覆盖归档会先删除该条目作者名下的全部资源（含二级与扩展值），再写入本次归档；每条都必须指定作者。"
      />
      <div v-if="items.length === 0" class="tablewrap">
        <el-empty description="清单为空，请回到目录扫描重新选择范围。" />
      </div>
      <ArchiveReviewTable
        v-else
        ref="reviewTable"
        :items="items"
        :codes="codes"
        :child-codes="childCodes"
        :type-tree="typeTree"
        :author-options="authorOptions"
        :correction-options="correctionOptions"
        :failed-keys="failedKeys"
        :precheck-errors="precheckErrors"
        @selection-change="onSelectionChange"
        @edit="openEditor"
        @edit-child="openChildEditor"
        @remove="removeItem"
      />

      <div class="batchbar">
        <span>已选 {{ selected.length }} / 共 {{ items.length }} 条</span>
        <el-button link data-test="select-all-rows" @click="selectAllRows">全选</el-button>
        <el-button link data-test="clear-rows" :disabled="selected.length === 0" @click="clearRows">
          取消全选
        </el-button>
        <el-button
          size="small"
          type="primary"
          plain
          data-test="open-batch"
          :disabled="selected.length === 0"
          @click="batchVisible = true"
        >
          批量填写
        </el-button>
        <span class="dim">只写入填写的字段，留空项保持原值；二级条目在展开行里逐条编辑</span>
      </div>
    </section>

    <ArchiveBatchDialog
      v-model:visible="batchVisible"
      :count="selected.length"
      :type-options="typeOptions"
      :author-options="authorOptions"
      :correction-options="correctionOptions"
      @apply="applyFill"
    />

    <ArchiveItemDialog
      v-model:visible="dialogVisible"
      :item="editing"
      :type-tree="typeTree"
      :type-options="typeOptions"
      :author-options="authorOptions"
      :correction-options="correctionOptions"
      @save="saveItem"
    />

    <ArchiveChildEditor
      v-model:visible="childEditingOpen"
      :item="childEditing"
      :child-name="childName"
      :type-tree="typeTree"
      :author-options="authorOptions"
      @save="saveChild"
    />

    <ArchiveResultDialog
      v-model:visible="resultVisible"
      :result="result"
      @done="goResources"
      @close="finishResult"
    />

    <ArchiveSheetDialog
      v-model:visible="sheetVisible"
      :file-name="sheetFileName"
      :report="sheetReport"
      :current-count="items.length"
      :parsing="sheetParsing"
      :importing="sheetImporting"
      :error="sheetError"
      @import="applySheet"
      @template="downloadSheetTemplate"
      @retry="openSheetPicker"
      @export-errors="exportSheetErrors"
      @file="loadSheetFile"
    />
  </AppShell>
</template>

<style scoped>
.sheet-file {
  display: none;
}
</style>
