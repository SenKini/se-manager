<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import ListAlerts from '@/components/ListAlerts.vue'
import PageHeader from '@/components/PageHeader.vue'
import { confirmAction } from '@/lib/confirm'
import { keepFilters } from '@/lib/listFilters'
import PagerFooter from '@/components/PagerFooter.vue'
import SelectAllBanner from '@/components/SelectAllBanner.vue'
import { useSelectAll } from '@/lib/selectAll'
import { useTableSort } from '@/lib/tableSort'

import ExportButton from '@/components/ExportButton.vue'
import { listOptions } from '@/features/dictionary/api'
import { exportPath } from '@/features/impexp/api'
import { DOWNLOAD_STATUS_ROOT_ID, RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import {
  archiveDownloads,
  deleteDownloads,
  fetchDownloadStats,
  listDownloads,
  promoteDownloads,
} from '../api'
import DownloadDetailDialog from '../components/DownloadDetailDialog.vue'
import DownloadFilterBar from '../components/DownloadFilterBar.vue'
import DownloadTable from '../components/DownloadTable.vue'
import PromoteRejectDialog from '../components/PromoteRejectDialog.vue'
import { STATUS_ARCHIVED } from '../types'
import type { DownloadRecord, DownloadSortField, DownloadStats, RejectedItem } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const PAGE_SIZE = 20
const router = useRouter()
const items = ref<DownloadRecord[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const statusId = ref<number | null>(null)
const typeId = ref<number | null>(null)
const dateRange = ref<[string, string] | null>(null)
const sort = useTableSort<DownloadSortField>()
keepFilters('download', { keyword, statusId, typeId, dateRange })
const stats = ref<DownloadStats | null>(null)
const types = ref<DictNode[]>([])
const statuses = ref<DictNode[]>([])
const loading = ref(false)
const error = ref('')
const notice = ref('')
const selected = ref<DownloadRecord[]>([])
const detail = ref<DownloadRecord | null>(null)
const detailVisible = ref(false)
const rejectVisible = ref(false)
const rejected = ref<RejectedItem[]>([])

let timer: ReturnType<typeof setTimeout> | undefined

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

function listParams(pageNo: number, size: number) {
  return {
    page: pageNo,
    size,
    keyword: keyword.value.trim() || undefined,
    status_id: statusId.value ?? undefined,
    type_id: typeId.value ?? undefined,
    date_from: dateRange.value?.[0],
    date_to: dateRange.value?.[1],
    ...sort.params.value,
  }
}

const {
  ids: allIds,
  all: allChosen,
  loading: allLoading,
  selectAll,
  clear: clearAll,
} = useSelectAll((pageNo, size) => listDownloads(listParams(pageNo, size)), { onError: report })
const batchIds = computed(() =>
  allChosen.value ? allIds.value : selected.value.map((row) => row.id),
)

function clearSelection() {
  selected.value = []
  clearAll()
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listDownloads(listParams(page.value, PAGE_SIZE))
    items.value = data.items
    total.value = data.total
    stats.value = await fetchDownloadStats()
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  try {
    const [typeList, statusList] = await Promise.all([
      listOptions(RESOURCE_TYPE_ROOT_ID),
      listOptions(DOWNLOAD_STATUS_ROOT_ID),
    ])
    types.value = typeList
    statuses.value = statusList
  } catch (cause) {
    report(cause)
  }
}

function applyFilter() {
  clearAll()
  page.value = 1
  void load()
}

function reset() {
  keyword.value = ''
  statusId.value = null
  typeId.value = null
  dateRange.value = null
  page.value = 1
  void load()
}

function openDetail(row: DownloadRecord) {
  detail.value = row
  detailVisible.value = true
}

function openEdit(row: DownloadRecord) {
  if (row.download_status_id === STATUS_ARCHIVED) {
    ElMessage.info('已归档的记录只读，不能编辑')
    return
  }
  void router.push({ name: 'download-edit', params: { id: row.id } })
}

async function promoteSelected() {
  if (batchIds.value.length === 0) return
  try {
    const result = await promoteDownloads(batchIds.value)
    if (result.rejected.length > 0) {
      rejected.value = result.rejected
      rejectVisible.value = true
      return
    }
    ElMessage.success(`已标记 ${result.promoted} 条为待归档`)
    clearSelection()
    await load()
  } catch (cause) {
    report(cause)
  }
}

async function archiveOne(row: DownloadRecord) {
  const ok = await confirmAction(
    '把这条记录标记为「已归档」？标记后记录只读，不能再编辑。',
    '标记为已归档',
    '确认标记',
  )
  if (!ok) return
  try {
    const result = await archiveDownloads([row.id])
    if (result.rejected.length > 0) {
      notice.value = result.rejected.map((item) => item.reason).join('；')
      return
    }
    ElMessage.success('已标记为已归档')
    notice.value = ''
    await load()
  } catch (cause) {
    report(cause)
  }
}

async function removeOne(row: DownloadRecord) {
  const ok = await confirmAction(
    '删除这条下载记录？磁盘上的文件不会被删除。',
    '删除下载记录',
    '确认删除',
  )
  if (!ok) return
  try {
    await deleteDownloads([row.id])
    ElMessage.success('已删除')
    await load()
  } catch (cause) {
    report(cause)
  }
}

async function batchDelete() {
  if (batchIds.value.length === 0) return
  const count = batchIds.value.length
  const ok = await confirmAction(
    `删除 ${count} 条下载记录？磁盘上的文件不会被删除。`,
    '批量删除',
    '确认删除',
  )
  if (!ok) return
  try {
    const result = await deleteDownloads(batchIds.value)
    const skipped = result.skipped.map((item) => `#${item.id}：${item.reason}`).join('；')
    notice.value = skipped
    ElMessage.success(`已删除 ${result.deleted.length} 条记录`)
    clearSelection()
    await load()
  } catch (cause) {
    report(cause)
  }
}

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([statusId, typeId, dateRange, sort.params], applyFilter)
watch(page, () => void load())
onMounted(() => {
  void loadOptions()
  void load()
})
</script>

<template>
  <AppShell>
    <PageHeader title="下载记录">
      <template #sub>
        <span v-if="stats">
          共 {{ stats.total }} 条 · 待下载 {{ stats.pending }} · 待归档 {{ stats.downloaded }} ·
          已归档
          {{ stats.archived }}
        </span>
        <span v-else>共 {{ total }} 条</span>
      </template>
      <el-button :loading="loading" @click="load">刷新</el-button>
      <ExportButton
        :path="
          exportPath('download', {
            keyword: keyword.trim() || undefined,
            status_id: statusId ?? undefined,
            type_id: typeId ?? undefined,
            date_from: dateRange?.[0],
            date_to: dateRange?.[1],
          })
        "
      />
      <el-button type="primary" @click="router.push({ name: 'download-new' })">新增记录</el-button>
    </PageHeader>

    <DownloadFilterBar
      v-model:keyword="keyword"
      v-model:status-id="statusId"
      v-model:type-id="typeId"
      v-model:date-range="dateRange"
      :types="types"
      :statuses="statuses"
      @reset="reset"
    />

    <section class="content">
      <ListAlerts :error="error" :notice="notice" />
      <div class="tablewrap">
        <DownloadTable
          :items="items"
          :loading="loading"
          @sort-change="sort.onSortChange"
          @selection-change="selected = $event"
          @detail="openDetail"
          @edit="openEdit"
          @archive="archiveOne"
          @remove="removeOne"
        />
      </div>

      <div v-if="selected.length > 0 || allChosen" class="batchbar">
        <SelectAllBanner
          :selected="batchIds.length"
          :total="total"
          :all="allChosen"
          :loading="allLoading"
          @select-all="selectAll"
          @clear="clearSelection"
        />
        <el-button v-if="!allChosen" link @click="clearSelection">取消选择</el-button>
        <el-button size="small" type="primary" plain @click="promoteSelected">
          标记为待归档
        </el-button>
        <el-button size="small" type="danger" @click="batchDelete">批量删除</el-button>
        <span class="dim">删除记录不会删除磁盘文件</span>
      </div>

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>

    <DownloadDetailDialog v-model:visible="detailVisible" :record="detail" />

    <PromoteRejectDialog v-model:visible="rejectVisible" :rejected="rejected" />
  </AppShell>
</template>
