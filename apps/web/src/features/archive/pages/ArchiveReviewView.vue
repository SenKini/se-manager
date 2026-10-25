<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'
import { listAuthorOptions } from '@/features/author/api'
import { listOptions } from '@/features/dictionary/api'
import { RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'

import ArchiveItemDialog from '../components/ArchiveItemDialog.vue'
import ArchiveResultDialog from '../components/ArchiveResultDialog.vue'
import { executeArchive, previewCodes } from '../api'
import { clearBatch, formatSize, loadBatch } from '../state'
import type { ArchiveBatchItem, ArchiveItemInput, ArchiveResult, DictOption } from '../types'

const router = useRouter()
const batch = loadBatch()
const items = ref<ArchiveBatchItem[]>(batch?.items ?? [])
const source = batch?.source ?? 'download'
const selected = ref<ArchiveBatchItem[]>([])
const codes = ref<Record<string, string>>({})
const typeOptions = ref<DictOption[]>([])
const authorOptions = ref<DictOption[]>([])
const fillType = ref<number | null>(null)
const fillAuthor = ref<number | null>(null)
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

function toInput(item: ArchiveBatchItem): ArchiveItemInput {
  return {
    download_id: item.download_id ?? null,
    path: item.path ?? null,
    title: item.title ?? null,
    type_id: item.type_id ?? null,
    author_id: item.author_id ?? null,
    correction_id: item.correction_id ?? null,
    date: item.date ?? null,
    remark: item.remark ?? null,
    children: item.children ?? [],
  }
}

async function loadOptions() {
  try {
    typeOptions.value = await listOptions(RESOURCE_TYPE_ROOT_ID)
    authorOptions.value = (await listAuthorOptions()).map((row) => ({
      id: row.id,
      label: row.name,
      value: null,
    }))
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function refreshCodes() {
  const rows = selected.value.length > 0 ? selected.value : items.value
  if (rows.length === 0) {
    codes.value = {}
    return
  }
  try {
    const data = await previewCodes(rows.map((row) => row.type_id ?? null))
    const next: Record<string, string> = {}
    rows.forEach((row, index) => {
      const code = data.codes[index]
      if (code) next[row.key] = code
    })
    codes.value = next
  } catch {
    codes.value = {}
  }
}

function onSelectionChange(rows: ArchiveBatchItem[]) {
  selected.value = rows
  void refreshCodes()
}

function applyFill() {
  if (selected.value.length === 0) return
  selected.value = selected.value.map((row) => ({
    ...row,
    type_id: fillType.value ?? row.type_id,
    author_id: fillAuthor.value ?? row.author_id,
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
  running.value = true
  error.value = ''
  try {
    result.value = await executeArchive(
      source,
      targets.value.map((item) => toInput(item)),
    )
    resultVisible.value = true
    if (result.value.failed === 0) clearBatch()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    running.value = false
  }
}

function backToEntry() {
  void router.push({ name: 'archive' })
}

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
        v-if="items.length === 0"
        class="error"
        title="清单为空，请从归档入口重新选择条目。"
        type="warning"
        :closable="false"
        show-icon
      />

      <div class="fillbar">
        <span class="dim">批量填写已选 {{ selected.length }} 条</span>
        <el-select v-model="fillType" clearable placeholder="类型" class="w150">
          <el-option
            v-for="option in typeOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
        <el-select v-model="fillAuthor" clearable filterable placeholder="作者" class="w180">
          <el-option
            v-for="option in authorOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
        <el-button :disabled="selected.length === 0" @click="applyFill">应用到已选</el-button>
        <span class="dim right">编号在归档时按类型自动分配</span>
      </div>

      <div class="tablewrap">
        <el-table :data="items" height="100%" row-key="key" @selection-change="onSelectionChange">
          <el-table-column type="selection" width="44" />
          <el-table-column label="编号" width="150">
            <template #default="{ row }">
              <span class="code">{{ codes[row.key] ?? '保存时生成' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="标题" min-width="240" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="t1">{{ row.title ?? '（未命名）' }}</span>
              <div class="t2">{{ row.display_path }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="110">
            <template #default="{ row }">
              {{ typeOptions.find((item) => item.id === row.type_id)?.label ?? '—' }}
            </template>
          </el-table-column>
          <el-table-column label="作者" width="120" show-overflow-tooltip>
            <template #default="{ row }">
              {{ authorOptions.find((item) => item.id === row.author_id)?.label ?? '—' }}
            </template>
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
          <el-table-column label="操作" width="96" align="right">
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

    <ArchiveItemDialog
      v-model:visible="dialogVisible"
      :item="editing"
      :type-options="typeOptions"
      :author-options="authorOptions"
      @save="saveItem"
    />

    <ArchiveResultDialog v-model:visible="resultVisible" :result="result" @done="goResources" />
  </AppShell>
</template>

<style scoped>
.content {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px 24px 18px;
  overflow: hidden;
}

.fillbar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border: 1px solid var(--line-soft);
  background: var(--surface);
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

.tablewrap {
  flex: 1;
  min-height: 0;
  border: 1px solid var(--line-soft);
  background: var(--surface);
}

.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
