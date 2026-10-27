<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import PagerFooter from '@/components/PagerFooter.vue'
import { keepFilters } from '@/lib/listFilters'

import ExportButton from '@/components/ExportButton.vue'
import { listAuthorOptions } from '@/features/author/api'
import { listOptions } from '@/features/dictionary/api'
import { exportPath } from '@/features/impexp/api'
import { RESOURCE_CORRECTION_ROOT_ID, RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import { deleteResources, listResources, openResource } from '../api'
import ResourceBatchBar from '../components/ResourceBatchBar.vue'
import ResourceBatchDeleteDialog from '../components/ResourceBatchDeleteDialog.vue'
import ResourceBatchDialog from '../components/ResourceBatchDialog.vue'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import ResourceFilterBar from '../components/ResourceFilterBar.vue'
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import type { Resource } from '../types'

const PAGE_SIZE = 20

const router = useRouter()
const items = ref<Resource[]>([])
const types = ref<DictNode[]>([])
const corrections = ref<DictNode[]>([])
const authors = ref<AuthorOption[]>([])
const total = ref(0)
const page = ref(1)
const typeId = ref<number | null>(null)
const authorId = ref<number | null>(null)
const correctionId = ref<number | null>(null)
const dateRange = ref<[string, string] | null>(null)
const keyword = ref('')
const view = ref<'table' | 'cards'>('table')
keepFilters('resource', { keyword, typeId, authorId, correctionId, dateRange, view })
const loading = ref(false)
const error = ref('')
const selected = ref<Resource[]>([])
const batchVisible = ref(false)
const batchDeleteVisible = ref(false)

let timer: ReturnType<typeof setTimeout> | undefined

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listResources({
      page: page.value,
      size: PAGE_SIZE,
      type_id: typeId.value ?? undefined,
      author_id: authorId.value ?? undefined,
      correction_id: correctionId.value ?? undefined,
      date_from: dateRange.value?.[0],
      date_to: dateRange.value?.[1],
      keyword: keyword.value.trim() || undefined,
    })
    items.value = data.items
    total.value = data.total
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

async function loadTypes() {
  try {
    const [typeList, correctionList, authorList] = await Promise.all([
      listOptions(RESOURCE_TYPE_ROOT_ID),
      listOptions(RESOURCE_CORRECTION_ROOT_ID),
      listAuthorOptions(),
    ])
    types.value = typeList
    corrections.value = correctionList
    authors.value = authorList
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function applyFilter() {
  page.value = 1
  void load()
}

function reset() {
  keyword.value = ''
  typeId.value = null
  authorId.value = null
  correctionId.value = null
  dateRange.value = null
  page.value = 1
  void load()
}

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([typeId, authorId, correctionId, dateRange], applyFilter)
watch(page, () => void load())
onMounted(() => {
  void loadTypes()
  void load()
})

const goNew = () => router.push({ name: 'resource-new' })
const goEdit = (id: number) => router.push({ name: 'resource-edit', params: { id } })
const openChildren = (id: number) =>
  router.push({ name: 'resource-children', params: { id: String(id) } })

function onSelection(rows: Resource[]) {
  selected.value = rows
}

function clearSelection() {
  selected.value = []
}

function openBatchFill() {
  if (selected.value.length === 0) return
  batchVisible.value = true
}

function onBatchApplied() {
  selected.value = []
  void load()
}

function onBatchDeleted() {
  selected.value = []
  void load()
}

async function openFile(row: Resource) {
  try {
    await openResource(row.id)
  } catch (cause) {
    ElMessage.error(cause instanceof Error ? cause.message : String(cause))
  }
}

async function remove(row: Resource) {
  try {
    await ElMessageBox.confirm(
      '确定删除「' +
        row.code +
        ' ' +
        row.title +
        '」吗？其二级资源与扩展值会一并删除，数据目录内的文件也会同步删除。',
      '删除资源',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    const result = await deleteResources([row.id])
    const parts = ['已删除']
    if (result.cascaded.length) parts.push('连带 ' + result.cascaded.length + ' 条二级')
    if (result.files_deleted.length) parts.push('删除文件 ' + result.files_deleted.length + ' 个')
    if (result.files_skipped.length) parts.push('跳过文件 ' + result.files_skipped.length + ' 个')
    ElMessage.success(parts.join('，'))
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>资源</h1>
        <p class="sub">共 {{ total }} 条一级资源</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <ExportButton
          :path="
            exportPath('resource', {
              keyword: keyword.trim() || undefined,
              type_id: typeId ?? undefined,
              author_id: authorId ?? undefined,
              correction_id: correctionId ?? undefined,
              date_from: dateRange?.[0],
              date_to: dateRange?.[1],
            })
          "
        />
        <el-button type="primary" @click="goNew">新增资源</el-button>
      </div>
    </header>

    <ResourceFilterBar
      v-model:keyword="keyword"
      v-model:type-id="typeId"
      v-model:author-id="authorId"
      v-model:correction-id="correctionId"
      v-model:date-range="dateRange"
      :types="types"
      :corrections="corrections"
      :authors="authors"
      @reset="reset"
    >
      <template #right>
        <el-radio-group v-model="view" class="seg" size="small">
          <el-radio-button value="table">列表</el-radio-button>
          <el-radio-button value="cards">卡片</el-radio-button>
        </el-radio-group>
      </template>
    </ResourceFilterBar>

    <section class="content">
      <el-alert
        v-if="error"
        class="error"
        :title="error"
        type="error"
        :closable="false"
        show-icon
      />
      <div v-else-if="view === 'table'" class="tablewrap">
        <el-table :data="items" height="100%" row-key="id" @selection-change="onSelection">
          <el-table-column type="selection" width="44" />
          <el-table-column label="编号" width="140">
            <template #default="{ row }"
              ><span class="code">{{ row.code }}</span></template
            >
          </el-table-column>
          <el-table-column label="标题 / 别名" min-width="200">
            <template #default="{ row }">
              <div class="t1">{{ row.title }}</div>
              <div v-if="row.alias" class="t2">{{ row.alias }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="96">
            <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="作者" width="120">
            <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="修正" width="100">
            <template #default="{ row }">{{ row.correction_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="日期" width="110">
            <template #default="{ row }"
              ><span class="dt">{{ row.date ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openFile(row)">打开</el-button>
              <el-button link type="primary" @click="goEdit(row.id)">编辑</el-button>
              <el-button link type="primary" @click="openChildren(row.id)">二级</el-button>
              <el-button link type="danger" @click="remove(row)">删除</el-button>
            </template>
          </el-table-column>
          <template #empty>还没有资源，点右上角「新增资源」开始。</template>
        </el-table>
      </div>
      <ResourceCardGrid v-else :items="items" @open="goEdit" />

      <ResourceBatchBar
        v-if="view === 'table' && selected.length > 0"
        :count="selected.length"
        @clear="clearSelection"
        @fill="openBatchFill"
        @delete="batchDeleteVisible = true"
      />

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>

    <ResourceBatchDialog
      v-model:visible="batchVisible"
      :ids="selected.map((row) => row.id)"
      :type-options="types"
      :author-options="authors"
      :correction-options="corrections"
      @applied="onBatchApplied"
    />
    <ResourceBatchDeleteDialog
      v-model:visible="batchDeleteVisible"
      :ids="selected.map((row) => row.id)"
      @deleted="onBatchDeleted"
    />
  </AppShell>
</template>
