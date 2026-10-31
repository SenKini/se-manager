<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import type { TableInstance } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import ListAlerts from '@/components/ListAlerts.vue'
import { fetchPreflight, listArchiveDownloads } from '../api'
import { fileStem, saveBatch } from '../state'
import type { ArchivableDownload, ArchiveBatchItem, Preflight } from '../types'

const router = useRouter()
const tableRef = ref<TableInstance>()
const preflight = ref<Preflight | null>(null)
const downloads = ref<ArchivableDownload[]>([])
const selected = ref<ArchivableDownload[]>([])
const loading = ref(false)
const error = ref('')

const blocked = computed(() => preflight.value?.blocked_reason ?? '')

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    preflight.value = await fetchPreflight()
    downloads.value = (await listArchiveDownloads()).items
    selected.value = []
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
}

/** 全选/取消全选逐行切换，勾选框状态与实际选中保持一致（表头全选在目录型记录里会漏掉禁用行）。 */
function toggleAll() {
  const chosen = new Set(selected.value.map((row) => row.id))
  const allChosen = downloads.value.length > 0 && downloads.value.every((row) => chosen.has(row.id))
  tableRef.value?.clearSelection()
  if (allChosen) return
  for (const row of downloads.value) tableRef.value?.toggleRowSelection(row, true)
}

function clearSelection() {
  tableRef.value?.clearSelection()
}

function next() {
  if (selected.value.length === 0) {
    ElMessage.warning('请先勾选要归档的下载记录')
    return
  }
  const items: ArchiveBatchItem[] = selected.value.map((row) => ({
    key: 'download-' + row.id,
    download_id: row.id,
    title: fileStem(row.path) || row.url,
    type_id: row.type_id,
    date: row.date,
    display_path: row.path ?? '',
    size_bytes: 0,
    modified_at: '',
    child_options: row.children ?? [],
  }))
  saveBatch({ source: 'download', items })
  void router.push({ name: 'archive-review' })
}

const back = () => router.push({ name: 'archive' })

onMounted(load)
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>归档 · 下载记录</h1>
        <p class="sub">可归档 {{ downloads.length }} 条 · 已选 {{ selected.length }} 条</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <el-button data-test="back-entry" @click="back">返回入口</el-button>
        <el-button
          type="primary"
          data-test="next-review"
          :disabled="selected.length === 0"
          @click="next"
        >
          下一步 · 确认一级清单
        </el-button>
      </div>
    </header>

    <el-steps class="steps" :active="1" simple>
      <el-step title="选择下载记录" />
      <el-step title="确认一级清单" />
      <el-step title="逐条编辑并归档" />
    </el-steps>

    <section class="content">
      <ListAlerts :error="error" :notice="blocked" />

      <div class="panel">
        <div class="panel-toolbar">
          <span class="dim">
            以「已下载路径」为依据，一条下载记录生成一条一级资源；路径是目录的可在清单里挑二级
          </span>
          <div class="tools">
            <span class="count">已选 {{ selected.length }} / 共 {{ downloads.length }} 条</span>
            <el-button link data-test="select-all-downloads" @click="toggleAll">全选</el-button>
            <el-button
              link
              data-test="clear-downloads"
              :disabled="selected.length === 0"
              @click="clearSelection"
            >
              取消全选
            </el-button>
          </div>
        </div>
        <div class="panel-body">
          <el-table
            v-auto-fit-columns
            ref="tableRef"
            :data="downloads"
            height="100%"
            row-key="id"
            @selection-change="selected = $event"
          >
            <el-table-column type="selection" width="44" />
            <el-table-column label="链接" min-width="240">
              <template #default="{ row }"
                ><span class="t1">{{ row.url }}</span></template
              >
            </el-table-column>
            <el-table-column label="作者" width="130">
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
            <el-table-column label="已下载路径" min-width="220">
              <template #default="{ row }">
                <span class="t2">{{ row.path ?? '—' }}</span>
                <!-- 目录型记录可以拆二级，标一下免得和单文件记录混着看（R-036）。 -->
                <el-tag v-if="row.is_dir" size="small" effect="plain" data-test="dir-tag"
                  >目录</el-tag
                >
              </template>
            </el-table-column>
            <template #empty>
              没有可归档的下载记录，先在下载记录里把状态推进为「待归档」。
            </template>
          </el-table>
        </div>
      </div>
    </section>
  </AppShell>
</template>

<style scoped>
.steps {
  margin: 0 24px;
}

.content {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  padding: 14px 24px 18px;
}

.tools {
  display: flex;
  align-items: center;
  gap: 9px;
}
</style>
