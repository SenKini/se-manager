<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'
import ListAlerts from '@/components/ListAlerts.vue'
import { fetchPreflight } from '../api'
import type { Preflight } from '../types'

const router = useRouter()
const preflight = ref<Preflight | null>(null)
const loading = ref(false)
const error = ref('')

const blocked = computed(() => preflight.value?.blocked_reason ?? '')
const downloadCount = computed(() => preflight.value?.archivable_downloads ?? 0)
const subdirCount = computed(() => preflight.value?.archive_subdirs ?? 0)
/** 两个来源都要求数据目录已配置，否则搬不进去，按钮直接禁用。 */
const ready = computed(() => Boolean(preflight.value?.data_dir))

async function load() {
  loading.value = true
  error.value = ''
  try {
    preflight.value = await fetchPreflight()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

const startDownloadArchive = () => router.push({ name: 'archive-downloads' })
const startScan = () => router.push({ name: 'archive-scan' })

onMounted(load)
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>归档</h1>
        <p class="sub">
          <span v-if="preflight">
            待归档 {{ downloadCount }} 条 · 归档目录 {{ preflight.archive_dir?.path ?? '未设置' }} ·
            数据目录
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
      <ListAlerts :error="error" :notice="blocked" />

      <div class="sources">
        <section class="panel">
          <header class="panel-head">
            <h3>从下载记录归档</h3>
            <span class="right count">可归档 {{ downloadCount }} 条</span>
          </header>
          <div class="panel-body source-body">
            <p class="desc">
              以「已下载路径」为依据，一条下载记录生成一条一级资源；归档成功后状态变为「已归档」。
            </p>
            <el-button
              type="primary"
              data-test="start-download"
              :disabled="downloadCount === 0 || !ready"
              @click="startDownloadArchive"
            >
              选择下载记录
            </el-button>
          </div>
        </section>

        <section class="panel">
          <header class="panel-head">
            <h3>从目录扫描归档</h3>
            <span class="right count">归档目录 {{ subdirCount }} 个子目录</span>
          </header>
          <div class="panel-body source-body">
            <p class="desc">
              在归档主目录下选择扫描范围，范围内每个条目生成一条一级资源，目录内的子条目可按需勾选为二级。
            </p>
            <el-button
              data-test="start-scan"
              :disabled="!preflight?.archive_dir || !ready"
              @click="startScan"
            >
              选择扫描范围
            </el-button>
          </div>
        </section>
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
</style>
