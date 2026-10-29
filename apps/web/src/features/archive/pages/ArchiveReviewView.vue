<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'
import ArchiveBatchDialog from '../components/ArchiveBatchDialog.vue'
import ArchiveChildEditor from '../components/ArchiveChildEditor.vue'
import ArchiveReviewTable from '../components/ArchiveReviewTable.vue'
import ArchiveItemDialog from '../components/ArchiveItemDialog.vue'
import ArchiveResultDialog from '../components/ArchiveResultDialog.vue'
import { executeArchive } from '../api'
import { confirmArchive } from '../confirm'
import { toInput } from '../mapping'
import { clearBatch, loadBatch, saveBatch } from '../state'
import { pruneItems, removeKeys } from '../useArchiveResult'
import { useArchiveOptions } from '../useArchiveOptions'
import { useArchivePrecheck } from '../useArchivePrecheck'
import { usePreviewCodes } from '../usePreviewCodes'
import { useUnsavedGuard } from '../useUnsavedGuard'
import type { ArchiveBatchItem, ArchiveFillFields, ArchiveMode, ArchiveResult } from '../types'

const router = useRouter()
const batch = loadBatch()
const items = ref<ArchiveBatchItem[]>(batch?.items ?? [])
const source = batch?.source ?? 'download'
const selected = ref<ArchiveBatchItem[]>([])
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
}

function onSelectionChange(rows: ArchiveBatchItem[]) {
  selected.value = rows
  reloadCodes()
}

function applyFill(fields: ArchiveFillFields) {
  if (selected.value.length === 0) return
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
  items.value = items.value.map((item) => (item.key === row.key ? row : item))
  selected.value = selected.value.map((item) => (item.key === row.key ? row : item))
  markDirty()
  reloadCodes()
}

function openChildEditor(item: ArchiveBatchItem, name: string) {
  childEditing.value = item
  childName.value = name
}

function saveChild(item: ArchiveBatchItem) {
  items.value = items.value.map((row) => (row.key === item.key ? item : row))
  syncItems([item])
  markDirty()
  reloadCodes()
}

async function submit() {
  if (targets.value.length === 0) return
  const rows = targets.value
  if (mode.value === 'replace' && rows.some((row) => !row.author_id)) {
    error.value = '覆盖归档要求每条都选择作者：会先删除该作者名下的全部资源。'
    return
  }
  running.value = true
  error.value = ''
  failedKeys.value = []
  const payload = rows.map((item) => toInput(item))
  try {
    const preview = await archiveCheck.run(source, mode.value, payload)
    if (!preview.ok) {
      error.value = archiveCheck.issues.value.join('；')
      return
    }
    if (!(await confirmArchive(mode.value, rows, preview.replace))) return
    result.value = await executeArchive(source, payload, mode.value)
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
  selected.value = []
  submitted.value = []
  persist()
  markClean()
  reloadCodes()
  result.value = null
}

/** 写缓存：清单空了就整批清掉，否则存剩下的条目。 */
function persist() {
  if (items.value.length === 0) clearBatch()
  else saveBatch({ source, items: items.value })
}

function removeItem(key: string) {
  items.value = removeKeys(items.value, [key])
  failedKeys.value = failedKeys.value.filter((item) => item !== key)
  selected.value = selected.value.filter((row) => row.key !== key)
  persist()
  reloadCodes()
}

const backToEntry = () => router.push({ name: 'archive' })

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
    <header class="top">
      <div class="titles">
        <h1>归档 · 确认清单</h1>
        <p class="sub">
          {{ source === 'download' ? '来自下载记录' : '来自目录扫描' }} · 一级 {{ items.length }} 条
          · 二级 {{ childTotal }} 条
        </p>
      </div>
      <div class="acts">
        <el-radio-group v-model="mode" class="seg" size="small">
          <el-radio-button value="incremental">增量归档</el-radio-button>
          <el-radio-button value="replace">覆盖作者资源</el-radio-button>
        </el-radio-group>
        <el-button data-test="back-entry" @click="backToEntry">返回入口</el-button>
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
        <el-empty description="清单为空，请从归档入口重新选择条目。" />
      </div>
      <ArchiveReviewTable
        v-else
        :items="items"
        :codes="codes"
        :child-codes="childCodes"
        :type-tree="typeTree"
        :author-options="authorOptions"
        :correction-options="correctionOptions"
        :failed-keys="failedKeys"
        @selection-change="onSelectionChange"
        @edit="openEditor"
        @edit-child="openChildEditor"
        @remove="removeItem"
      />

      <div v-if="items.length > 0" class="batchbar">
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
  </AppShell>
</template>
