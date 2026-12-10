<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import PagerFooter from '@/components/PagerFooter.vue'

import { copyText } from '@/lib/clipboard'

import { exportUrl, fetchDifferences, fetchJob } from '../api'
import { collectPaths } from '../collectPaths'
import { scopeNote } from '../scopeNote'
import { KIND_ALL, KIND_LABELS, KIND_ORDER } from '../types'
import type { DiffItem, DiffKindFilter, ReconcileSummary } from '../types'

const PAGE_SIZE = 100
const route = useRoute()
const router = useRouter()

const jobId = computed(() => (typeof route.query.job === 'string' ? route.query.job : ''))
const summary = ref<ReconcileSummary | null>(null)
const kind = ref<DiffKindFilter>(KIND_ALL)
const items = ref<DiffItem[]>([])
const total = ref(0)
const page = ref(1)
const loading = ref(false)
const error = ref('')

const tabs = computed(() => [
  { value: KIND_ALL, label: KIND_LABELS[KIND_ALL], count: summary.value?.total_diffs ?? 0 },
  ...KIND_ORDER.map((value) => ({
    value,
    label: KIND_LABELS[value],
    count: summary.value?.counts[value] ?? 0,
  })),
])
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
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
const cancelled = computed(() => summary.value?.status === 'cancelled')
const scopeHint = computed(() => (summary.value ? scopeNote(summary.value.scope.dir_type_id) : ''))

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

function kindLabel(value: string): string {
  return KIND_LABELS[value as DiffKindFilter] ?? value
}

async function loadSummary() {
  if (!jobId.value) {
    error.value = '缺少对账任务号，请先运行一次检查'
    return
  }
  try {
    summary.value = await fetchJob(jobId.value)
    const first = KIND_ORDER.find((value) => (summary.value?.counts[value] ?? 0) > 0)
    kind.value = first ?? KIND_ALL
  } catch (cause) {
    report(cause)
  }
}

async function loadItems() {
  if (!jobId.value) return
  loading.value = true
  error.value = ''
  try {
    const data = await fetchDifferences(
      jobId.value,
      kind.value,
      (page.value - 1) * PAGE_SIZE,
      PAGE_SIZE,
    )
    items.value = data.items
    total.value = data.total
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
}

/** 复制的是当前分类的**全部**路径（分页拉完），不是当前页那 100 条（R-028 / Q-20）。 */
async function copyPaths() {
  if (!jobId.value) return
  try {
    const paths = await collectPaths(jobId.value, kind.value, total.value)
    if (paths.length === 0) {
      ElMessage.info('当前分类没有可复制的路径')
      return
    }
    const failed = await copyText(paths.join('\n'))
    if (failed) {
      ElMessage.error(failed)
      return
    }
    ElMessage.success('已复制 ' + paths.length + ' 条' + kindLabel(kind.value) + '路径')
  } catch (cause) {
    report(cause)
  }
}

function download() {
  if (!jobId.value) return
  const anchor = document.createElement('a')
  anchor.href = exportUrl(jobId.value, kind.value)
  anchor.download = ''
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
}

function restart() {
  void router.push({ name: 'reconcile' })
}

watch(kind, () => {
  page.value = 1
  void loadItems()
})
watch(page, () => void loadItems())

onMounted(async () => {
  await loadSummary()
  await loadItems()
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>对账结果</h1>
        <p class="sub">
          <span v-if="summary">
            {{ summary.started_at }} · {{ scopeText }} · 差异 {{ summary.total_diffs }} 项
          </span>
          <span v-else>只读检查结果</span>
        </p>
        <p v-if="scopeHint" class="sub scope">{{ scopeHint }}</p>
      </div>
      <div class="acts">
        <el-button @click="restart">重新检查</el-button>
        <el-button type="primary" plain @click="router.push({ name: 'resources' })">
          返回资源
        </el-button>
      </div>
    </header>

    <section class="filters">
      <el-radio-group v-model="kind" class="seg">
        <el-radio-button v-for="tab in tabs" :key="tab.value" :value="tab.value">
          {{ tab.label }}（{{ tab.count }}）
        </el-radio-button>
      </el-radio-group>
      <span class="fright" />
      <el-button size="small" data-test="copy-paths" @click="copyPaths">
        复制{{ kindLabel(kind) }}路径
      </el-button>
      <el-button size="small" type="primary" @click="download">导出差异清单</el-button>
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
        v-if="cancelled"
        class="error"
        title="检查被中断：以下结果只包含已扫描的部分"
        type="warning"
        :closable="false"
        show-icon
      />
      <div class="tablewrap">
        <el-table v-auto-fit-columns v-loading="loading" :data="items" height="100%" row-key="path">
          <el-table-column label="编号" width="160">
            <template #default="{ row }">
              <span v-if="row.code" class="code">{{ row.code }}</span>
              <span v-else class="dim">—</span>
            </template>
          </el-table-column>
          <el-table-column label="标题" min-width="220">
            <template #default="{ row }">
              <span v-if="row.title" class="t1">{{ row.title }}</span>
              <span v-else class="dim">—</span>
            </template>
          </el-table-column>
          <el-table-column label="期望路径" min-width="320">
            <template #default="{ row }">
              <span v-if="row.path" class="t2">{{ row.path }}</span>
              <span v-else class="dim">—</span>
            </template>
          </el-table-column>
          <el-table-column label="差异" min-width="240">
            <template #default="{ row }">
              <el-tag v-if="kind === KIND_ALL" class="kind-tag" size="small" effect="plain">
                {{ kindLabel(row.kind) }}
              </el-tag>
              <span class="reason">{{ row.reason }}</span>
            </template>
          </el-table-column>
          <template #empty>没有这一类差异。</template>
        </el-table>
      </div>

      <PagerFooter
        v-model:page="page"
        :page-size="PAGE_SIZE"
        :total="total"
        :label="`第 ${page} / ${totalPages} 页 · 共 ${total} 项`"
        note="导出内容与当前分类一致（xlsx）"
      />
    </section>
  </AppShell>
</template>

<style scoped>
.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}

.error {
  margin: 8px 24px 0;
}

.kind-tag {
  margin-right: 8px;
}

.reason {
  font-size: 12px;
  color: var(--ink-2);
}

.note {
  margin-left: auto;
}
</style>
