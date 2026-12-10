<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { confirmAction } from '@/lib/confirm'
import { keepFilters } from '@/lib/listFilters'
import PagerFooter from '@/components/PagerFooter.vue'

import { listOptions } from '@/features/dictionary/api'
import { CONFIG_TYPE_ROOT_ID } from '@/features/config/types'
import { deleteConfigs, fetchConfigStats, listConfigs, setMainConfig } from '../api'
import BackupDialog from '@/features/backup/components/BackupDialog.vue'
import ConfigDialog from '../components/ConfigDialog.vue'
import type { ConfigDeleteResult, ConfigStats, DirConfig } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const PAGE_SIZE = 20

const items = ref<DirConfig[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const typeId = ref<number | null>(null)
keepFilters('config', { keyword, typeId })
const stats = ref<ConfigStats[]>([])
const types = ref<DictNode[]>([])
const loading = ref(false)
const error = ref('')
const notice = ref('')
const selected = ref<DirConfig[]>([])
const dialogVisible = ref(false)
const editing = ref<DirConfig | null>(null)
const backupVisible = ref(false)

let timer: ReturnType<typeof setTimeout> | undefined

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listConfigs({
      page: page.value,
      size: PAGE_SIZE,
      keyword: keyword.value.trim() || undefined,
      type_id: typeId.value ?? undefined,
    })
    items.value = data.items
    total.value = data.total
    stats.value = await fetchConfigStats()
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  try {
    types.value = await listOptions(CONFIG_TYPE_ROOT_ID)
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
  typeId.value = null
  page.value = 1
  void load()
}

function onSelection(rows: DirConfig[]) {
  selected.value = rows
}

function openCreate() {
  editing.value = null
  dialogVisible.value = true
}

function openEdit(config: DirConfig) {
  editing.value = config
  dialogVisible.value = true
}

async function promote(config: DirConfig) {
  try {
    await setMainConfig(config.id)
    ElMessage.success(`已设为「${config.type_label ?? ''}」主目录`)
    await load()
  } catch (cause) {
    report(cause)
  }
}

function reportSkipped(result: ConfigDeleteResult) {
  notice.value = result.skipped.map((item) => `${item.path || item.id}：${item.reason}`).join('；')
}

async function removeOne(config: DirConfig) {
  const ok = await confirmAction(
    `删除目录配置「${config.path}」？主目录需先切换为普通目录。`,
    '删除目录配置',
    '确认删除',
  )
  if (!ok) return
  try {
    const result = await deleteConfigs([config.id])
    reportSkipped(result)
    if (result.deleted.length > 0) ElMessage.success('已删除目录配置')
    await load()
  } catch (cause) {
    report(cause)
  }
}

async function batchDelete() {
  if (selected.value.length === 0) return
  const ok = await confirmAction(
    `删除选中的 ${selected.value.length} 个目录配置？主目录需先切换为普通目录。`,
    '批量删除目录配置',
    '确认删除',
  )
  if (!ok) return
  try {
    const result = await deleteConfigs(selected.value.map((item) => item.id))
    reportSkipped(result)
    ElMessage.success(`已删除 ${result.deleted.length} 个目录配置`)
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
watch(typeId, applyFilter)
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
        <h1>目录配置</h1>
        <p class="sub">
          <span v-for="item in stats" :key="String(item.type_id)" class="chip">
            {{ item.type_label ?? '未分类' }} {{ item.total }}
          </span>
          <span v-if="stats.length === 0">共 {{ total }} 个目录</span>
        </p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <el-button data-test="open-backups" @click="backupVisible = true">数据库备份</el-button>
        <el-button type="primary" @click="openCreate">新增目录</el-button>
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索路径" clearable />
      <el-select v-model="typeId" style="width: 150px" placeholder="全部目录类型" clearable>
        <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
      </el-select>
      <el-button link type="primary" @click="reset">重置</el-button>
      <span class="fright hint">同一目录类型只允许一个主目录</span>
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
        <el-table
          v-auto-fit-columns
          :data="items"
          height="100%"
          row-key="id"
          @selection-change="onSelection"
        >
          <el-table-column type="selection" width="44" />
          <el-table-column label="路径" min-width="320">
            <template #default="{ row }">
              <span class="t1 path">{{ row.path }}</span>
            </template>
          </el-table-column>
          <el-table-column label="目录类型" width="120">
            <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="主目录" width="150">
            <template #default="{ row }">
              <el-tag v-if="row.is_main" size="small" effect="plain">主目录</el-tag>
              <el-button v-else link type="primary" @click="promote(row)">设为主目录</el-button>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="130" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" :disabled="row.is_main" @click="removeOne(row)">
                删除
              </el-button>
            </template>
          </el-table-column>
          <template #empty>还没有目录配置，点右上角「新增目录」开始。</template>
        </el-table>
      </div>

      <div class="batchbar">
        <span>已选 {{ selected.length }} 项</span>
        <el-button link :disabled="selected.length === 0" @click="selected = []"
          >取消选择</el-button
        >
        <el-button
          size="small"
          type="danger"
          :disabled="selected.length === 0"
          @click="batchDelete"
        >
          批量删除
        </el-button>
        <span class="dim">主目录需先切换为普通目录才能删除</span>
      </div>

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>

    <ConfigDialog v-model:visible="dialogVisible" :config="editing" :types="types" @saved="load" />
    <BackupDialog v-model:visible="backupVisible" />
  </AppShell>
</template>

<style scoped>
.hint,
.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}

.chip {
  margin-right: 12px;
}

.path {
  font-family: var(--font-mono);
  font-size: 12px;
}

.batchbar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 24px;
  font-size: 12.5px;
  color: var(--ink-2);
  background: var(--brass-wash);
  border-top: 1px solid var(--line-soft);
}

.notice {
  margin: 8px 24px 0;
}
</style>
