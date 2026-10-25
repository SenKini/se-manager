<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'

import ReconcileCounts from '../components/ReconcileCounts.vue'

import { listOptions } from '@/features/dictionary/api'
import { RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import type { DictNode } from '@/features/dictionary/types'

import { cancelJob, fetchJob, startJob } from '../api'
import { DIR_TYPE_ARCHIVE, DIR_TYPE_RESOURCE } from '../types'
import type { ReconcileSummary } from '../types'

const POLL_MS = 700
const router = useRouter()

const dirType = ref<number>(DIR_TYPE_RESOURCE)
const typeIds = ref<number[]>([])
const types = ref<DictNode[]>([])
const summary = ref<ReconcileSummary | null>(null)
const starting = ref(false)
const cancelling = ref(false)
const error = ref('')
let pollTimer: ReturnType<typeof setTimeout> | undefined

const running = computed(() => summary.value?.status === 'running')
const finished = computed(() => summary.value !== null && summary.value.status !== 'running')
const dirLabel = computed(() => (dirType.value === DIR_TYPE_ARCHIVE ? '归档目录' : '资源目录'))
const scopeText = computed(() => {
  const current = summary.value
  if (!current) return ''
  const labels = current.scope.type_labels.map((item) => item.label)
  return (
    current.scope.dir_type_label +
    ' · ' +
    (current.scope.all_types ? '全部类型' : labels.join('、')) +
    ' · 全量'
  )
})
const statusText = computed(() => {
  const status = summary.value?.status
  if (status === 'done') return '检查完成'
  if (status === 'cancelled') return '已中断（结果仅含已扫描部分）'
  if (status === 'failed') return '检查失败'
  return '检查中…'
})

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

function stopPolling() {
  if (pollTimer !== undefined) {
    clearTimeout(pollTimer)
    pollTimer = undefined
  }
}

async function loadTypes() {
  try {
    types.value = await listOptions(RESOURCE_TYPE_ROOT_ID)
  } catch (cause) {
    report(cause)
  }
}

async function tick(jobId: string) {
  try {
    summary.value = await fetchJob(jobId)
    if (summary.value.status === 'running') {
      pollTimer = setTimeout(() => void tick(jobId), POLL_MS)
    }
  } catch (cause) {
    report(cause)
  }
}

async function start() {
  if (starting.value) return
  starting.value = true
  error.value = ''
  stopPolling()
  try {
    summary.value = await startJob({
      dir_type_id: dirType.value,
      type_ids: [...typeIds.value],
    })
    await tick(summary.value.job_id)
  } catch (cause) {
    report(cause)
  } finally {
    starting.value = false
  }
}

async function cancel() {
  const jobId = summary.value?.job_id
  if (!jobId || cancelling.value) return
  cancelling.value = true
  try {
    await cancelJob(jobId)
    stopPolling()
    await tick(jobId)
  } catch (cause) {
    report(cause)
  } finally {
    cancelling.value = false
  }
}

function openResult() {
  const jobId = summary.value?.job_id
  if (!jobId) return
  void router.push({ name: 'reconcile-result', query: { job: jobId } })
}

onMounted(() => void loadTypes())
onBeforeUnmount(stopPolling)
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>对账</h1>
        <p class="sub">只读检查：文件缺失、未登记文件、重复编号、流水号异常、孤儿扩展值</p>
      </div>
      <div class="acts">
        <el-button v-if="running" type="danger" plain :loading="cancelling" @click="cancel">
          中断检查
        </el-button>
        <el-button v-if="finished" type="primary" plain @click="openResult">
          查看差异明细
        </el-button>
      </div>
    </header>

    <section class="filters">
      <span class="label">目录类型</span>
      <el-radio-group v-model="dirType" class="seg" :disabled="running">
        <el-radio-button :value="DIR_TYPE_ARCHIVE">归档目录</el-radio-button>
        <el-radio-button :value="DIR_TYPE_RESOURCE">资源目录</el-radio-button>
      </el-radio-group>
      <span class="label">资源类型</span>
      <el-select
        v-model="typeIds"
        multiple
        collapse-tags
        clearable
        placeholder="全部类型"
        style="width: 240px"
        :disabled="running"
      >
        <el-option v-for="item in types" :key="item.id" :label="item.label" :value="item.id" />
      </el-select>
      <el-button type="primary" :loading="starting || running" @click="start">
        {{ finished ? '重新检查' : '开始检查' }}
      </el-button>
      <span class="fright hint">检查范围：{{ dirLabel }}全量；只读，不修改任何数据</span>
    </section>

    <section class="content">
      <div class="scroll">
        <el-alert
          v-if="error"
          class="error"
          :title="error"
          type="error"
          :closable="false"
          show-icon
        />

        <el-card class="panel" shadow="never">
          <template #header>
            <div class="panel-head">
              <span>执行进度</span>
              <span class="dim">{{ statusText }}</span>
            </div>
          </template>
          <p v-if="!summary" class="dim">还未开始检查。选择范围后点「开始检查」。</p>
          <template v-else>
            <p class="scope">{{ scopeText }}</p>
            <p class="dim mono">主目录：{{ summary.scope.root }}</p>
            <div class="progress">
              <el-progress
                v-if="running"
                :percentage="0"
                indeterminate
                :show-text="false"
                :stroke-width="8"
              />
              <el-progress
                v-else
                :percentage="100"
                :status="summary.status === 'failed' ? 'exception' : 'success'"
                :show-text="false"
                :stroke-width="8"
              />
            </div>
            <div class="metrics">
              <span
                >已扫描 <b class="mono">{{ summary.scanned }}</b> 个条目</span
              >
              <span
                >已用 <b class="mono">{{ summary.elapsed_seconds }}</b> 秒</span
              >
              <span v-if="summary.skipped_dirs.length"
                >跳过 <b class="mono">{{ summary.skipped_dirs.length }}</b> 个不可读目录</span
              >
            </div>
            <p v-if="summary.current" class="dim mono ellipsis">{{ summary.current }}</p>
          </template>
        </el-card>

        <ReconcileCounts v-if="finished && summary" :summary="summary" />
      </div>
    </section>
  </AppShell>
</template>

<style scoped>
.label {
  font-size: 12px;
  color: var(--mute);
}

.hint,
.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}

.scroll {
  flex: 1;
  min-height: 0;
  padding: 16px 24px 24px;
  overflow: auto;
}

.error {
  margin-bottom: 12px;
}

.panel {
  margin-bottom: 16px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: var(--font-serif);
  font-size: 14px;
}

.scope {
  margin: 0 0 4px;
  font-size: 12.5px;
  color: var(--ink-2);
}

.mono {
  font-family: var(--font-mono);
}

.ellipsis {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.progress {
  margin: 12px 0 8px;
}

.metrics {
  display: flex;
  gap: 22px;
  font-size: 12px;
  color: var(--mute);
}

.metrics b {
  color: var(--ink);
}
</style>
