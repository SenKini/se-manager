<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import ExportButton from '@/components/ExportButton.vue'
import ListAlerts from '@/components/ListAlerts.vue'
import PageHeader from '@/components/PageHeader.vue'
import PagerFooter from '@/components/PagerFooter.vue'
import { keepFilters } from '@/lib/listFilters'
import { useSelectAll } from '@/lib/selectAll'
import { useTableSort } from '@/lib/tableSort'

import { exportPath } from '@/features/impexp/api'
import { deleteResources, listResources, openResource } from '../api'
import ResourceBatchBar from '../components/ResourceBatchBar.vue'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import ResourceFilterBar from '../components/ResourceFilterBar.vue'
import ResourceTable from '../components/ResourceTable.vue'
import ResourceTypeTabs from '../components/ResourceTypeTabs.vue'
import { useResourceExtras } from '../useResourceExtras'
import { useResourceOptions } from '../useResourceOptions'
import type { Resource, ResourceListParams, ResourceSortField } from '../types'

const PAGE_SIZE = 20

const router = useRouter()
const items = ref<Resource[]>([])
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
const report = (message: string) => (error.value = message)
/** 分类 tab 决定筛选条件，同时决定表格末端的扩展字段列（「全部」没有扩展列）。 */
const { roots, categories, corrections, authors, load: loadOptions } = useResourceOptions(report)
const { fields: extraFields, load: loadExtras } = useResourceExtras(report)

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
} = useSelectAll((pageNo, size) => listResources(listParams(pageNo, size)), { onError: report })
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
    report(cause instanceof Error ? cause.message : String(cause))
  } finally {
    loading.value = false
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
// immediate：从编辑页返回时 tab 会由 keepFilters 回填，扩展列得跟着补上。
watch(typeId, (value) => void loadExtras(value === null ? [] : [value]), { immediate: true })
watch(page, () => void load())
// 卡片视图没有勾选语义，切过去就清掉选择，避免批量操作作用在看不见的行上。
watch(view, () => clearSelection())
onMounted(() => {
  void loadOptions()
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
    report(cause instanceof Error ? cause.message : String(cause))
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

    <ResourceTypeTabs v-model:type-id="typeId" :categories="categories" />

    <ResourceFilterBar
      v-model:keyword="keyword"
      v-model:author-id="authorId"
      v-model:correction-id="correctionId"
      v-model:date-range="dateRange"
      :show-type="false"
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
      <ListAlerts :error="error" />
      <div v-if="!error && view === 'table'" class="tablewrap">
        <ResourceTable
          :items="items"
          :child-type-ids="childTypeIds"
          :extra-fields="extraFields"
          @sort-change="sort.onSortChange"
          @selection-change="selected = $event"
          v-bind="rowEvents"
        />
      </div>
      <ResourceCardGrid
        v-else-if="!error"
        :items="items"
        :child-type-ids="childTypeIds"
        v-bind="rowEvents"
      />

      <ResourceBatchBar
        v-if="view === 'table' && (selected.length > 0 || allChosen)"
        :ids="batchIds"
        :total="total"
        :all="allChosen"
        :loading="allLoading"
        :type-options="categories"
        :author-options="authors"
        :correction-options="corrections"
        @select-all="selectAll"
        @clear="clearSelection"
        @applied="onBatchDone"
      />

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>
  </AppShell>
</template>
