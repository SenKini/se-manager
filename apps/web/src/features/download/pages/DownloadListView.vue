<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'

import ExportButton from '@/components/ExportButton.vue'
import { listOptions } from '@/features/dictionary/api'
import { exportPath } from '@/features/impexp/api'
import { DOWNLOAD_STATUS_ROOT_ID, RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import { deleteDownloads, fetchDownloadStats, listDownloads, promoteDownloads } from '../api'
import DownloadDetailDialog from '../components/DownloadDetailDialog.vue'
import PromoteRejectDialog from '../components/PromoteRejectDialog.vue'
import { STATUS_ARCHIVED, STATUS_DOWNLOADED, STATUS_PENDING } from '../types'
import type { DownloadRecord, DownloadStats, RejectedItem } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const PAGE_SIZE = 20
const TAG_TYPES: Record<number, 'info' | 'warning' | 'success'> = {
  [STATUS_PENDING]: 'info',
  [STATUS_DOWNLOADED]: 'warning',
  [STATUS_ARCHIVED]: 'success',
}

const router = useRouter()
const items = ref<DownloadRecord[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const statusId = ref<number | null>(null)
const typeId = ref<number | null>(null)
const dateRange = ref<[string, string] | null>(null)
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

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
let timer: ReturnType<typeof setTimeout> | undefined

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listDownloads({
      page: page.value,
      size: PAGE_SIZE,
      keyword: keyword.value.trim() || undefined,
      status_id: statusId.value ?? undefined,
      type_id: typeId.value ?? undefined,
      date_from: dateRange.value?.[0],
      date_to: dateRange.value?.[1],
    })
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
  void router.push({ name: 'download-edit', params: { id: row.id } })
}

async function promoteSelected() {
  if (selected.value.length === 0) return
  try {
    const result = await promoteDownloads(selected.value.map((row) => row.id))
    if (result.rejected.length > 0) {
      rejected.value = result.rejected
      rejectVisible.value = true
      return
    }
    ElMessage.success(`已标记 ${result.promoted} 条为待归档`)
    selected.value = []
    await load()
  } catch (cause) {
    report(cause)
  }
}

async function batchDelete() {
  if (selected.value.length === 0) return
  const count = selected.value.length
  try {
    await ElMessageBox.confirm(`删除 ${count} 条下载记录？磁盘上的文件不会被删除。`, '批量删除', {
      type: 'warning',
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    const result = await deleteDownloads(selected.value.map((row) => row.id))
    const skipped = result.skipped.map((item) => `#${item.id}：${item.reason}`).join('；')
    notice.value = skipped
    ElMessage.success(`已删除 ${result.deleted.length} 条记录`)
    selected.value = []
    await load()
  } catch (cause) {
    report(cause)
  }
}

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([statusId, typeId, dateRange], applyFilter)
watch(page, () => void load())
onMounted(() => {
  void loadOptions()
  void load()
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>下载记录</h1>
        <p class="sub">
          <span v-if="stats">
            共 {{ stats.total }} 条 · 待下载 {{ stats.pending }} · 待归档 {{ stats.downloaded }} ·
            已归档 {{ stats.archived }}
          </span>
          <span v-else>共 {{ total }} 条</span>
        </p>
      </div>
      <div class="acts">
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
        <el-button type="primary" @click="router.push({ name: 'download-new' })">
          新增记录
        </el-button>
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索链接或作者" clearable />
      <el-select v-model="statusId" style="width: 150px" placeholder="全部状态" clearable>
        <el-option
          v-for="status in statuses"
          :key="status.id"
          :label="status.label"
          :value="status.id"
        />
      </el-select>
      <el-select v-model="typeId" style="width: 140px" placeholder="全部类型" clearable>
        <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="起始日期"
        end-placeholder="结束日期"
        style="width: 240px"
      />
      <el-button link type="primary" @click="reset">重置</el-button>
      <span class="fright hint">按日期倒序</span>
    </section>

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
        v-if="notice"
        class="notice"
        :title="notice"
        type="warning"
        :closable="false"
        show-icon
      />
      <div class="tablewrap">
        <el-table :data="items" height="100%" row-key="id" @selection-change="selected = $event">
          <el-table-column type="selection" width="44" />
          <el-table-column label="链接" min-width="240" show-overflow-tooltip>
            <template #default="{ row }"
              ><span class="t1">{{ row.url }}</span></template
            >
          </el-table-column>
          <el-table-column label="作者" width="130" show-overflow-tooltip>
            <template #default="{ row }">{{ row.author ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="类型" width="96">
            <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="日期" width="112">
            <template #default="{ row }"
              ><span class="dt">{{ row.date ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="状态" width="104">
            <template #default="{ row }">
              <el-tag
                :type="TAG_TYPES[row.download_status_id] ?? 'info'"
                size="small"
                effect="plain"
              >
                {{ row.status_label ?? row.download_status_id }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="已下载路径" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">
              <span v-if="row.path" class="t2">{{ row.path }}</span>
              <span v-else class="dim">—</span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openDetail(row)">查看</el-button>
              <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            </template>
          </el-table-column>
          <template #empty>还没有下载记录，点右上角「新增记录」开始。</template>
        </el-table>
      </div>

      <div v-if="selected.length > 0" class="batchbar">
        <span>已选 {{ selected.length }} 项</span>
        <el-button link @click="selected = []">取消选择</el-button>
        <el-button size="small" type="primary" plain @click="promoteSelected">
          标记为待归档
        </el-button>
        <el-button size="small" type="danger" @click="batchDelete">批量删除</el-button>
        <span class="dim">删除记录不会删除磁盘文件</span>
      </div>

      <footer class="pager">
        <span class="count">第 {{ page }} / {{ totalPages }} 页 · 每页 {{ PAGE_SIZE }} 条</span>
        <el-pagination
          v-model:current-page="page"
          class="pages"
          layout="prev, pager, next"
          :page-size="PAGE_SIZE"
          :total="total"
          :pager-count="5"
          background
        />
      </footer>
    </section>

    <DownloadDetailDialog v-model:visible="detailVisible" :record="detail" />

    <PromoteRejectDialog v-model:visible="rejectVisible" :rejected="rejected" />
  </AppShell>
</template>
