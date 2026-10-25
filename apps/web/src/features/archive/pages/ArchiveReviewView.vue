<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'
import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import {
  RESOURCE_CORRECTION_ROOT_ID,
  RESOURCE_TYPE_ROOT_ID,
  type DictNode,
} from '@/features/dictionary/types'
import { typeLabelOf } from '@/features/resource/typeOptions'

import ArchiveBatchDialog from '../components/ArchiveBatchDialog.vue'
import ArchiveFillBar from '../components/ArchiveFillBar.vue'
import ArchiveChildPreview from '../components/ArchiveChildPreview.vue'
import ArchiveItemDialog from '../components/ArchiveItemDialog.vue'
import ArchiveResultDialog from '../components/ArchiveResultDialog.vue'
import { executeArchive, previewCodes } from '../api'
import { confirmArchive } from '../confirm'
import { toInput } from '../mapping'
import { clearBatch, formatSize, loadBatch } from '../state'
import type {
  ArchiveBatchItem,
  ArchiveFillFields,
  ArchiveMode,
  ArchiveResult,
  DictOption,
  PreviewCodeItem,
} from '../types'

const router = useRouter()
const batch = loadBatch()
const items = ref<ArchiveBatchItem[]>(batch?.items ?? [])
const source = batch?.source ?? 'download'
const selected = ref<ArchiveBatchItem[]>([])
const codes = ref<Record<string, string>>({})
const childCodes = ref<Record<string, string>>({})
const typeTree = ref<DictNode[]>([])
const typeOptions = ref<DictOption[]>([])
const authorOptions = ref<DictOption[]>([])
const correctionOptions = ref<DictOption[]>([])
const mode = ref<ArchiveMode>('incremental')
const batchVisible = ref(false)
const editing = ref<ArchiveBatchItem | null>(null)
const dialogVisible = ref(false)
const running = ref(false)
const error = ref('')
const result = ref<ArchiveResult | null>(null)
const resultVisible = ref(false)

const targets = computed(() => (selected.value.length > 0 ? selected.value : items.value))
const childTotal = computed(() =>
  items.value.reduce((sum, item) => sum + (item.children?.length ?? 0), 0),
)

async function loadOptions() {
  try {
    const tree = await fetchTree()
    typeTree.value = tree.roots
    typeOptions.value = tree.roots.find((node) => node.id === RESOURCE_TYPE_ROOT_ID)?.children ?? []
    correctionOptions.value = await listOptions(RESOURCE_CORRECTION_ROOT_ID)
    authorOptions.value = (await listAuthorOptions()).map((row) => ({
      id: row.id,
      label: row.name,
      value: null,
    }))
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function previewItem(row: ArchiveBatchItem): PreviewCodeItem {
  return {
    type_id: row.type_id ?? null,
    children: (row.children ?? []).map((child) => child.type_id ?? null),
  }
}

async function refreshCodes() {
  const rows = selected.value.length > 0 ? selected.value : items.value
  if (rows.length === 0) {
    codes.value = {}
    childCodes.value = {}
    return
  }
  try {
    const data = await previewCodes(rows.map(previewItem))
    const next: Record<string, string> = {}
    const nextChildren: Record<string, string> = {}
    rows.forEach((row, index) => {
      const code = data.codes[index]
      if (code) next[row.key] = code
      const children = row.children ?? []
      const childRows = data.children[index] ?? []
      children.forEach((child, position) => {
        const childCode = childRows[position]
        if (childCode) nextChildren[row.key + '#' + child.name] = childCode
      })
    })
    codes.value = next
    childCodes.value = nextChildren
  } catch {
    codes.value = {}
    childCodes.value = {}
  }
}

function itemTypeLabel(typeId: number | null): string {
  return typeLabelOf(typeTree.value, typeId)
}

function authorLabel(authorId: number | null): string {
  if (authorId === null) return '—'
  return authorOptions.value.find((item) => item.id === authorId)?.label ?? '—'
}

function onSelectionChange(rows: ArchiveBatchItem[]) {
  selected.value = rows
  void refreshCodes()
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
  void refreshCodes()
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
  void refreshCodes()
}

async function submit() {
  if (targets.value.length === 0) return
  const rows = targets.value
  if (mode.value === 'replace' && rows.some((row) => !row.author_id)) {
    error.value = '覆盖归档要求每条都选择作者：会先删除该作者名下的全部资源。'
    return
  }
  if (!(await confirmArchive(mode.value, rows))) return
  running.value = true
  error.value = ''
  try {
    result.value = await executeArchive(
      source,
      rows.map((item) => toInput(item)),
      mode.value,
    )
    resultVisible.value = true
    if (result.value.failed === 0) clearBatch()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    running.value = false
  }
}

const backToEntry = () => void router.push({ name: 'archive' })

function goResources() {
  resultVisible.value = false
  void router.push({ name: 'resources' })
}

onMounted(() => {
  void loadOptions()
  void refreshCodes()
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
        <el-button data-test="back-entry" @click="backToEntry">返回入口</el-button>
        <el-button
          type="primary"
          data-test="execute-archive"
          :loading="running"
          :disabled="items.length === 0"
          @click="submit"
        >
          开始归档（{{ targets.length }} 条）
        </el-button>
      </div>
    </header>

    <section class="content review-content">
      <el-alert
        v-if="error"
        class="error"
        :title="error"
        type="error"
        :closable="false"
        show-icon
      />
      <el-alert
        v-if="items.length === 0"
        class="error"
        title="清单为空，请从归档入口重新选择条目。"
        type="warning"
        :closable="false"
        show-icon
      />

      <ArchiveFillBar
        v-model:mode="mode"
        :selected-count="selected.length"
        @open-batch="batchVisible = true"
      />

      <el-alert
        v-if="mode === 'replace'"
        class="warn"
        type="warning"
        :closable="false"
        show-icon
        title="覆盖归档会先删除该条目作者名下的全部资源（含二级与扩展值），再写入本次归档；每条都必须指定作者。"
      />

      <div class="tablewrap">
        <el-table :data="items" height="100%" row-key="key" @selection-change="onSelectionChange">
          <el-table-column type="selection" width="44" />
          <el-table-column type="expand" width="40">
            <template #default="{ row }">
              <ArchiveChildPreview
                :item="row"
                :type-tree="typeTree"
                :author-options="authorOptions"
                :child-codes="childCodes"
              />
            </template>
          </el-table-column>
          <el-table-column label="编号" width="150">
            <template #default="{ row }">
              <span class="code">{{ codes[row.key] ?? '保存时生成' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="标题" min-width="240">
            <template #default="{ row }">
              <span class="t1">{{ row.title ?? '（未命名）' }}</span>
              <div class="t2">{{ row.display_path }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="110">
            <template #default="{ row }">{{ itemTypeLabel(row.type_id) }}</template>
          </el-table-column>
          <el-table-column label="作者" width="120">
            <template #default="{ row }">{{ authorLabel(row.author_id) }}</template>
          </el-table-column>
          <el-table-column label="日期" width="110">
            <template #default="{ row }"
              ><span class="dt">{{ row.date ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="二级" width="80">
            <template #default="{ row }">{{ row.children?.length ?? 0 }}</template>
          </el-table-column>
          <el-table-column label="大小" width="96">
            <template #default="{ row }">
              {{ row.size_bytes > 0 ? formatSize(row.size_bytes) : '—' }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="96" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" data-test="edit-item" @click="openEditor(row)">
                编辑
              </el-button>
            </template>
          </el-table-column>
          <template #empty>清单为空</template>
        </el-table>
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
      :type-options="typeOptions"
      :type-tree="typeTree"
      :author-options="authorOptions"
      :correction-options="correctionOptions"
      @save="saveItem"
    />

    <ArchiveResultDialog v-model:visible="resultVisible" :result="result" @done="goResources" />
  </AppShell>
</template>
