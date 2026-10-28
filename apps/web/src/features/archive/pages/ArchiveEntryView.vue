<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { fetchPreflight, listArchiveDownloads } from '../api'
import { fileStem, saveBatch } from '../state'
import type { ArchivableDownload, ArchiveBatchItem, Preflight } from '../types'

const router = useRouter()
const preflight = ref<Preflight | null>(null)
const downloads = ref<ArchivableDownload[]>([])
const selected = ref<ArchivableDownload[]>([])
const loading = ref(false)
const error = ref('')

const blocked = computed(() => preflight.value?.blocked_reason ?? '')
const downloadCount = computed(() => selected.value.length)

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

function startDownloadArchive() {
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

function startScan() {
  void router.push({ name: 'archive-scan' })
}

onMounted(load)
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>归档</h1>
        <p class="sub">
          <span v-if="preflight">
            待归档 {{ preflight.archivable_downloads }} 条 · 归档目录
            {{ preflight.archive_dir?.path ?? '未设置' }} · 数据目录
            {{ preflight.data_dir?.path ?? '未设置' }}
          </span>
          <span v-else>把已下载条目与扫描结果搬进资源库</span>
        </p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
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
        v-if="blocked"
        class="error"
        :title="blocked"
        type="warning"
        :closable="false"
        show-icon
      />

      <div class="sources">
        <section class="panel">
          <header class="panel-head">
            <h3>从下载记录归档</h3>
            <span class="right count">可归档 {{ downloads.length }} 条</span>
          </header>
          <div class="panel-body source-body">
            <p class="desc">
              以「已下载路径」为依据，一条下载记录生成一条一级资源；归档成功后状态变为「已归档」。
            </p>
            <el-button
              type="primary"
              data-test="start-download"
              :disabled="downloads.length === 0 || !preflight?.data_dir"
              @click="startDownloadArchive"
            >
              开始归档（{{ downloadCount }} 条）
            </el-button>
          </div>
        </section>

        <section class="panel">
          <header class="panel-head">
            <h3>从目录扫描归档</h3>
            <span class="right count">
              归档目录 {{ preflight?.archive_subdirs ?? 0 }} 个子目录
            </span>
          </header>
          <div class="panel-body source-body">
            <p class="desc">
              在归档主目录下选择扫描范围，范围内每个条目生成一条一级资源，目录内的子条目可按需勾选为二级。
            </p>
            <el-button
              data-test="start-scan"
              :disabled="!preflight?.archive_dir || !preflight?.data_dir"
              @click="startScan"
            >
              选择扫描范围
            </el-button>
          </div>
        </section>
      </div>

      <div class="section-title">
        可归档的下载记录
        <span class="dim">共 {{ downloads.length }} 条 · 已选 {{ selected.length }} 条</span>
        <el-button link data-test="entry-select-all" @click="selected = [...downloads]">
          全选
        </el-button>
        <el-button
          link
          data-test="entry-clear"
          :disabled="selected.length === 0"
          @click="selected = []"
        >
          取消全选
        </el-button>
      </div>
      <div class="tablewrap">
        <el-table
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
          <template #empty>没有可归档的下载记录，先在下载记录里把状态推进为「待归档」。</template>
        </el-table>
      </div>
    </section>
  </AppShell>
</template>

<style scoped>
.content {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 18px 24px;
  overflow: auto;
}

.sources {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.source-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: flex-start;
  padding: 14px 18px 18px;
  overflow: visible;
}

.desc {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--ink-2);
}

.section-title {
  display: flex;
  align-items: baseline;
  gap: 10px;
  font-size: 13px;
  color: var(--ink-2);
}

.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}

.tablewrap {
  flex: 1;
  min-height: 320px;
  border: 1px solid var(--line-soft);
  background: var(--surface);
}
</style>
