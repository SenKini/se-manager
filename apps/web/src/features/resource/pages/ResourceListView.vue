<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import PageHeader from '@/components/PageHeader.vue'
import PagerFooter from '@/components/PagerFooter.vue'
import { keepFilters } from '@/lib/listFilters'
import { useSelectAll } from '@/lib/selectAll'
import { useTableSort } from '@/lib/tableSort'

import ExportButton from '@/components/ExportButton.vue'
import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { exportPath } from '@/features/impexp/api'
import { RESOURCE_CORRECTION_ROOT_ID, RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import { deleteResources, listResources, openResource } from '../api'
import ResourceBatchBar from '../components/ResourceBatchBar.vue'
import ResourceBatchDeleteDialog from '../components/ResourceBatchDeleteDialog.vue'
import ResourceBatchDialog from '../components/ResourceBatchDialog.vue'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import ResourceFilterBar from '../components/ResourceFilterBar.vue'
import ResourceTable from '../components/ResourceTable.vue'
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import type { Resource, ResourceListParams, ResourceSortField } from '../types'

const PAGE_SIZE = 20

const router = useRouter()
const items = ref<Resource[]>([])
const types = ref<DictNode[]>([])
const roots = ref<DictNode[]>([])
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
const sort = useTableSort<ResourceSortField>()
keepFilters('resource', { keyword, typeId, authorId, correctionId, dateRange, view, page })
const loading = ref(false)
const error = ref('')
const selected = ref<Resource[]>([])
const batchVisible = ref(false)
const batchDeleteVisible = ref(false)

let timer: ReturnType<typeof setTimeout> | undefined

function listParams(pageNo: number, size: number): ResourceListParams {
  return {
    page: pageNo,
    size,
    type_id: typeId.value ?? undefined,
    author_id: authorId.value ?? undefined,
    correction_id: correctionId.value ?? undefined,
    date_from: dateRange.value?.[0],
    date_to: dateRange.value?.[1],
    keyword: keyword.value.trim() || undefined,
    ...sort.params.value,
  }
}

const {
  ids: allIds,
  all: allChosen,
  loading: allLoading,
  selectAll,
  clear: clearAll,
} = useSelectAll((pageNo, size) => listResources(listParams(pageNo, size)), {
  onError: (message) => (error.value = message),
})
const batchIds = computed(() =>
  allChosen.value ? allIds.value : selected.value.map((row) => row.id),
)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listResources(listParams(page.value, PAGE_SIZE))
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
    const [typeList, tree, correctionList, authorList] = await Promise.all([
      listOptions(RESOURCE_TYPE_ROOT_ID),
      fetchTree(),
      listOptions(RESOURCE_CORRECTION_ROOT_ID),
      listAuthorOptions(),
    ])
    types.value = typeList
    roots.value = tree.roots
    corrections.value = correctionList
    authors.value = authorList
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

/** 拥有二级类型的资源类型 id 集合：命中时才在列表里展示「二级」入口。 */
const childTypeIds = computed(() => {
  const set = new Set<number>()
  for (const root of roots.value) {
    for (const node of root.children) {
      if (node.children.length > 0) set.add(node.id)
    }
  }
  return set
})

function applyFilter() {
  clearAll()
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
watch([typeId, authorId, correctionId, dateRange, sort.params], applyFilter)
watch(page, () => void load())
onMounted(() => {
  void loadTypes()
  void load()
})

const goNew = () => router.push({ name: 'resource-new' })
const goEdit = (id: number) => router.push({ name: 'resource-edit', params: { id } })
const openChildren = (id: number) =>
  router.push({ name: 'resource-children', params: { id: String(id) } })
const rowEvents = { onOpen: openFile, onEdit: goEdit, onChildren: openChildren, onRemove: remove }

function clearSelection() {
  selected.value = []
  clearAll()
}

function onBatchDone() {
  clearSelection()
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
    <PageHeader title="资源">
      <template #sub>共 {{ total }} 条一级资源</template>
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
    </PageHeader>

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
        <ResourceTable
          :items="items"
          :child-type-ids="childTypeIds"
          @sort-change="sort.onSortChange"
          @selection-change="selected = $event"
          v-bind="rowEvents"
        />
      </div>
      <ResourceCardGrid v-else :items="items" :child-type-ids="childTypeIds" v-bind="rowEvents" />

      <ResourceBatchBar
        v-if="view === 'table' && (selected.length > 0 || allChosen)"
        :ids="batchIds"
        :total="total"
        :all="allChosen"
        :loading="allLoading"
        @select-all="selectAll"
        @clear="clearSelection"
        @fill="batchVisible = true"
        @delete="batchDeleteVisible = true"
        @applied="onBatchDone"
      />

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>

    <ResourceBatchDialog
      v-model:visible="batchVisible"
      :ids="batchIds"
      :type-options="types"
      :author-options="authors"
      :correction-options="corrections"
      @applied="onBatchDone"
    />
    <ResourceBatchDeleteDialog
      v-model:visible="batchDeleteVisible"
      :ids="batchIds"
      @deleted="onBatchDone"
    />
  </AppShell>
</template>
