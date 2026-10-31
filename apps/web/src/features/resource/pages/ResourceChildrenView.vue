<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import ListAlerts from '@/components/ListAlerts.vue'
import PageHeader from '@/components/PageHeader.vue'
import PagerFooter from '@/components/PagerFooter.vue'
import { useSelectAll } from '@/lib/selectAll'
import { useTableSort } from '@/lib/tableSort'

import { deleteResources, getResource, listChildren, openResource } from '../api'
import ResourceBatchBar from '../components/ResourceBatchBar.vue'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import ResourceFilterBar from '../components/ResourceFilterBar.vue'
import ResourceTable from '../components/ResourceTable.vue'
import ResourceTypeTabs from '../components/ResourceTypeTabs.vue'
import { FILE_TYPE_FILE } from '../fileTypes'
import { childTypeNodes, typeHasChildren } from '../typeOptions'
import { useResourceExtras } from '../useResourceExtras'
import { useResourceOptions } from '../useResourceOptions'
import type { Resource, ResourceListParams, ResourceSortField } from '../types'

const PAGE_SIZE = 20

const route = useRoute()
const router = useRouter()

const parent = ref<Resource | null>(null)
const items = ref<Resource[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const typeId = ref<number | null>(null)
const correctionId = ref<number | null>(null)
const dateRange = ref<[string, string] | null>(null)
const selected = ref<Resource[]>([])
const view = ref<'table' | 'cards'>('table')
const loading = ref(false)
const error = ref('')
const sort = useTableSort<ResourceSortField>()

const report = (message: string) => (error.value = message)
const { roots, corrections, authors, load: loadOptions } = useResourceOptions(report)
const { fields: extraFields, load: loadExtras } = useResourceExtras(report)

const parentId = computed(() => Number(route.params.id))
/** 父级本身是单个文件时不产生二级资源（R-014）。 */
const parentIsFile = computed(() => parent.value?.file_type_id === FILE_TYPE_FILE)
/** 仅当一级资源类型拥有二级类型时才允许新增二级资源。 */
const parentHasChildTypes = computed(() =>
  typeHasChildren(roots.value, parent.value?.type_id ?? null),
)
/** 「新增二级」入口：类型下有二级类型，且父级不是单个文件。 */
const canAddChild = computed(() => !parentIsFile.value && parentHasChildTypes.value)
/** 没有入口时的原因，按父级是文件 / 类型没二级类型分开说。 */
const childTip = computed(() =>
  parentIsFile.value
    ? '该一级资源是单个文件，不支持二级资源'
    : '该资源类型没有二级类型，不支持二级资源',
)
/** 分类 tab：上级类型下的二级类型，没有二级类型时只剩「全部」。 */
const childTypes = computed(() => childTypeNodes(roots.value, parent.value?.type_id ?? null))
/** 扩展列跟着当前分类 tab 走，和一级列表同一套规则（「全部」只展示公有列）。 */
watch(typeId, (value) => void loadExtras(value === null ? [] : [value]), { immediate: true })

function listParams(pageNo: number, size: number): ResourceListParams {
  return {
    page: pageNo,
    size,
    type_id: typeId.value ?? undefined,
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
} = useSelectAll((pageNo, size) => listChildren(parentId.value, listParams(pageNo, size)), {
  onError: report,
})
const batchIds = computed(() =>
  allChosen.value ? allIds.value : selected.value.map((row) => row.id),
)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listChildren(parentId.value, listParams(page.value, PAGE_SIZE))
    items.value = data.items
    total.value = data.total
  } catch (cause) {
    report(cause instanceof Error ? cause.message : String(cause))
  } finally {
    loading.value = false
  }
}

async function loadParent() {
  try {
    parent.value = await getResource(parentId.value)
  } catch (cause) {
    report(cause instanceof Error ? cause.message : String(cause))
  }
}

/** 卡片视图的空态：一条二级都没有和筛不到结果是两回事。 */
const filtered = computed(() =>
  [keyword.value.trim(), typeId.value, correctionId.value, dateRange.value].some(Boolean),
)
const emptyText = computed(() =>
  !filtered.value && total.value === 0
    ? '这个一级资源还没有二级条目，点右上角「新增二级」添加。'
    : '没有匹配的二级资源，调整筛选或点「重置」',
)

let timer: ReturnType<typeof setTimeout> | undefined

function applyFilter() {
  clearAll()
  page.value = 1
  void load()
}

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([typeId, correctionId, dateRange, sort.params], applyFilter)
watch(page, () => void load())

function reset() {
  keyword.value = ''
  typeId.value = null
  correctionId.value = null
  dateRange.value = null
  page.value = 1
  void load()
}

// 卡片视图没有勾选语义，切过去就清掉选择，避免批量操作作用在看不见的行上。
watch(view, () => clearSelection())

function clearSelection() {
  selected.value = []
  clearAll()
}

function onBatchDone() {
  clearSelection()
  void load()
}

const back = () => router.push({ name: 'resources' })
const goNewChild = () =>
  router.push({ name: 'resource-new', query: { parent_id: String(parentId.value) } })

const openEdit = (id: number) => router.push({ name: 'resource-edit', params: { id: String(id) } })
const cardEvents = { onOpen: openFile, onEdit: openEdit, onRemove: remove }

async function openFile(child: Resource) {
  try {
    await openResource(child.id)
  } catch (cause) {
    ElMessage.error(cause instanceof Error ? cause.message : String(cause))
  }
}

async function remove(child: Resource) {
  try {
    await ElMessageBox.confirm(
      '确定删除二级资源「' +
        child.code +
        ' ' +
        child.title +
        '」吗？库内记录与扩展值会删除，数据目录内的文件也会同步删除。',
      '删除二级资源',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    const result = await deleteResources([child.id])
    const parts = ['已删除']
    if (result.files_deleted.length) parts.push('删除文件 ' + result.files_deleted.length + ' 个')
    if (result.files_skipped.length) parts.push('跳过文件 ' + result.files_skipped.length + ' 个')
    ElMessage.success(parts.join('，'))
    await load()
  } catch (cause) {
    report(cause instanceof Error ? cause.message : String(cause))
  }
}

watch(
  () => route.params.id,
  () => {
    // 换父级时筛选条件多半不适用（类型 tab 甚至不存在），整组清掉重新加载。
    reset()
    void loadParent()
  },
)

onMounted(() => {
  void loadOptions()
  void loadParent()
  void load()
})
</script>

<template>
  <AppShell>
    <PageHeader title="二级资源">
      <template #sub>
        <span v-if="parent">{{ parent.code }} {{ parent.title }} · </span>
        共 {{ total }} 条二级资源
      </template>
      <el-button :loading="loading" @click="load">刷新</el-button>
      <el-button @click="back">返回资源列表</el-button>
      <el-button v-if="canAddChild" type="primary" data-test="new-child" @click="goNewChild">
        新增二级
      </el-button>
    </PageHeader>

    <ResourceTypeTabs
      v-if="childTypes.length > 0"
      v-model:type-id="typeId"
      :categories="childTypes"
    />

    <ResourceFilterBar
      v-model:keyword="keyword"
      v-model:correction-id="correctionId"
      v-model:date-range="dateRange"
      :show-type="false"
      :show-author="false"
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
      <el-alert
        v-if="!canAddChild"
        data-test="file-parent-tip"
        type="info"
        :closable="false"
        show-icon
        :title="childTip"
      />
      <div v-if="!error && view === 'table'" class="tablewrap">
        <ResourceTable
          :items="items"
          :extra-fields="extraFields"
          @sort-change="sort.onSortChange"
          @selection-change="selected = $event"
          @open="openFile"
          @edit="openEdit"
          @remove="remove"
        />
      </div>
      <ResourceCardGrid v-else-if="!error" :items="items" :empty="emptyText" v-bind="cardEvents" />

      <ResourceBatchBar
        v-if="view === 'table' && (selected.length > 0 || allChosen)"
        :ids="batchIds"
        :total="total"
        :all="allChosen"
        :loading="allLoading"
        :author-options="authors"
        :correction-options="corrections"
        :show-type="false"
        @select-all="selectAll"
        @clear="clearSelection"
        @applied="onBatchDone"
      />

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>
  </AppShell>
</template>
