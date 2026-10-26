<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { keepFilters } from '@/lib/listFilters'
import PagerFooter from '@/components/PagerFooter.vue'

import ExportButton from '@/components/ExportButton.vue'
import { listOptions } from '@/features/dictionary/api'
import { exportPath } from '@/features/impexp/api'
import { FAVORITE_STATUS_ROOT_ID, RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import { deleteAuthors, fetchAuthorStats, listAuthors } from '../api'
import AuthorBatchDialog from '../components/AuthorBatchDialog.vue'
import AuthorDeleteDialog from '../components/AuthorDeleteDialog.vue'
import AuthorDialog from '../components/AuthorDialog.vue'
import type { Author, AuthorDeleteResult, AuthorStats } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const PAGE_SIZE = 20

const items = ref<Author[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const favoriteStatusId = ref<number | null>(null)
const typeId = ref<number | null>(null)
keepFilters('author', { keyword, favoriteStatusId, typeId })
const stats = ref<AuthorStats | null>(null)
const types = ref<DictNode[]>([])
const statuses = ref<DictNode[]>([])
const loading = ref(false)
const error = ref('')
const notice = ref('')
const selected = ref<Author[]>([])

const dialogVisible = ref(false)
const batchFillVisible = ref(false)
const editing = ref<Author | null>(null)
const deleteVisible = ref(false)
const deleting = ref<{ id: number; name: string } | null>(null)

let timer: ReturnType<typeof setTimeout> | undefined

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listAuthors({
      page: page.value,
      size: PAGE_SIZE,
      keyword: keyword.value.trim() || undefined,
      favorite_status_id: favoriteStatusId.value ?? undefined,
      type_id: typeId.value ?? undefined,
    })
    items.value = data.items
    total.value = data.total
    stats.value = await fetchAuthorStats()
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
      listOptions(FAVORITE_STATUS_ROOT_ID),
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
  favoriteStatusId.value = null
  typeId.value = null
  page.value = 1
  void load()
}

function onSelection(rows: Author[]) {
  selected.value = rows
}

function openCreate() {
  editing.value = null
  dialogVisible.value = true
}

function openEdit(author: Author) {
  editing.value = author
  dialogVisible.value = true
}

function openDelete(author: Author) {
  deleting.value = { id: author.id, name: author.name }
  deleteVisible.value = true
}

function reportSkipped(result: AuthorDeleteResult) {
  if (result.skipped.length === 0) return
  notice.value = result.skipped.map((item) => `${item.name || item.id}：${item.reason}`).join('；')
}

async function onDeleted(result: AuthorDeleteResult) {
  reportSkipped(result)
  ElMessage.success(`已删除 ${result.deleted.length} 位作者`)
  await load()
}

async function onBatchApplied() {
  selected.value = []
  await load()
}

async function batchDelete() {
  if (selected.value.length === 0) return
  const count = selected.value.length
  try {
    await ElMessageBox.confirm(
      `删除 ${count} 位作者？名下资源与扩展字段值会一并删除，操作不可恢复。`,
      '批量删除作者',
      { type: 'warning', confirmButtonText: '确认删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    const result = await deleteAuthors(selected.value.map((item) => item.id))
    reportSkipped(result)
    ElMessage.success(`已删除 ${result.deleted.length} 位作者`)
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
watch([favoriteStatusId, typeId], applyFilter)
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
        <h1>作者</h1>
        <p class="sub">
          <span v-if="stats">
            共 {{ stats.total }} 位 · 完全 {{ stats.complete }} · 部分 {{ stats.partial }} · 未知
            {{ stats.unknown }}
          </span>
          <span v-else>共 {{ total }} 位</span>
        </p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <ExportButton
          :path="
            exportPath('author', {
              keyword: keyword.trim() || undefined,
              status_id: favoriteStatusId ?? undefined,
              type_id: typeId ?? undefined,
            })
          "
        />
        <el-button type="primary" @click="openCreate">新增作者</el-button>
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索作者名称" clearable />
      <el-select
        v-model="favoriteStatusId"
        style="width: 150px"
        placeholder="全部收藏状态"
        clearable
      >
        <el-option
          v-for="status in statuses"
          :key="status.id"
          :label="status.label"
          :value="status.id"
        />
      </el-select>
      <el-select v-model="typeId" style="width: 140px" placeholder="全部作者类型" clearable>
        <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
      </el-select>
      <el-button link type="primary" @click="reset">重置</el-button>
      <span class="fright hint">按名称排序</span>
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
        <el-table :data="items" height="100%" row-key="id" @selection-change="onSelection">
          <el-table-column type="selection" width="44" />
          <el-table-column label="作者名称" min-width="200">
            <template #default="{ row }">
              <span class="t1">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="作者类型" width="220">
            <template #default="{ row }">
              <span v-if="row.types.length === 0" class="dim">—</span>
              <el-tag
                v-for="type in row.types"
                :key="type.id"
                class="type-tag"
                size="small"
                effect="plain"
              >
                {{ type.label }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="收藏状态" width="120">
            <template #default="{ row }">{{ row.favorite_status_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="截至日期" width="130">
            <template #default="{ row }"
              ><span class="dt">{{ row.deadline ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="备注" min-width="160">
            <template #default="{ row }">{{ row.remark ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="130" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" @click="openDelete(row)">删除</el-button>
            </template>
          </el-table-column>
          <template #empty>还没有作者，点右上角「新增作者」开始。</template>
        </el-table>
      </div>

      <div v-if="selected.length > 0" class="batchbar">
        <span>已选 {{ selected.length }} 项</span>
        <el-button link @click="selected = []">取消选择</el-button>
        <el-button
          size="small"
          type="primary"
          plain
          data-test="open-author-batch"
          @click="batchFillVisible = true"
        >
          批量填写
        </el-button>
        <el-button size="small" type="danger" @click="batchDelete">批量删除</el-button>
        <span class="dim">删除作者会连带删除名下资源</span>
      </div>

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>

    <AuthorDialog
      v-model:visible="dialogVisible"
      :author="editing"
      :types="types"
      :statuses="statuses"
      @saved="load"
    />
    <AuthorDeleteDialog v-model:visible="deleteVisible" :author="deleting" @deleted="onDeleted" />
    <AuthorBatchDialog
      v-model:visible="batchFillVisible"
      :ids="selected.map((row) => row.id)"
      :types="types"
      :statuses="statuses"
      @applied="onBatchApplied"
    />
  </AppShell>
</template>

<style scoped>
.type-tag {
  margin-right: 4px;
}
</style>
