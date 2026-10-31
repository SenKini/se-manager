<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'

import AppShell from '@/components/AppShell.vue'
import { keepFilters } from '@/lib/listFilters'
import PagerFooter from '@/components/PagerFooter.vue'

import ExportButton from '@/components/ExportButton.vue'
import { queryString } from '@/api/download'

import { getLog, listLogs } from '../api'
import type { LogDetail, LogSummary } from '../types'

const PAGE_SIZE = 20

const LEVELS = ['INFO', 'WARN', 'ERROR']
const TAG_TYPE: Record<string, 'info' | 'warning' | 'danger'> = {
  INFO: 'info',
  WARN: 'warning',
  ERROR: 'danger',
}

const items = ref<LogSummary[]>([])
const total = ref(0)
const page = ref(1)
const level = ref<string | null>(null)
const keyword = ref('')
const dateRange = ref<[string, string] | null>(null)
keepFilters('log', { keyword, level, dateRange })
const loading = ref(false)
const error = ref('')
const detail = ref<LogDetail | null>(null)
const detailVisible = ref(false)

interface DetailSection {
  label: string
  rows: string[]
}

const SECTION_LABELS = ['执行前：', '执行后：']

const detailView = computed(() => {
  const lines = (detail.value?.content ?? '')
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.length > 0)
  const title = lines.shift() ?? ''
  const sections: DetailSection[] = []
  let current: DetailSection | null = null
  for (const line of lines) {
    const label = SECTION_LABELS.includes(line) ? line : ''
    if (label) {
      current = { label, rows: [] }
      sections.push(current)
      continue
    }
    if (current === null) {
      current = { label: '', rows: [] }
      sections.push(current)
    }
    current.rows.push(line)
  }
  return { title, sections }
})

let timer: ReturnType<typeof setTimeout> | undefined

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listLogs({
      page: page.value,
      size: PAGE_SIZE,
      level: level.value ?? undefined,
      keyword: keyword.value.trim() || undefined,
      date_from: dateRange.value?.[0],
      date_to: dateRange.value?.[1],
    })
    items.value = data.items
    total.value = data.total
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

function applyFilter() {
  page.value = 1
  void load()
}

function reset() {
  keyword.value = ''
  level.value = null
  dateRange.value = null
  page.value = 1
  void load()
}

function tagType(type: string) {
  return TAG_TYPE[type] ?? 'info'
}

async function openDetail(id: number) {
  error.value = ''
  try {
    detail.value = await getLog(id)
    detailVisible.value = true
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([level, dateRange], applyFilter)
watch(page, () => void load())
onMounted(load)
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>日志</h1>
        <p class="sub">共 {{ total }} 条 · 只追加，按时间倒序</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <ExportButton
          :path="
            '/logs/export' +
            queryString({
              level: level ?? undefined,
              keyword: keyword.trim() || undefined,
              date_from: dateRange?.[0],
              date_to: dateRange?.[1],
            })
          "
        />
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索操作内容" clearable />
      <el-select v-model="level" style="width: 120px" placeholder="全部级别" clearable>
        <el-option v-for="item in LEVELS" :key="item" :label="item" :value="item" />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="起始日期"
        end-placeholder="结束日期"
        range-separator="-"
        style="width: 240px"
      />
      <el-button link type="primary" @click="reset">重置</el-button>
      <span class="fright hint">点击行末「详情」查看完整内容</span>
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
      <div v-else class="tablewrap">
        <el-table v-auto-fit-columns :data="items" height="100%" row-key="id">
          <el-table-column label="时间" width="170">
            <template #default="{ row }"
              ><span class="dt">{{ row.time }}</span></template
            >
          </el-table-column>
          <el-table-column label="级别" width="100">
            <template #default="{ row }">
              <el-tag size="small" :type="tagType(row.type)" effect="plain">{{ row.type }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="摘要" min-width="260">
            <template #default="{ row }">{{ row.summary }}</template>
          </el-table-column>
          <el-table-column label="操作" width="96" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openDetail(row.id)">详情</el-button>
            </template>
          </el-table-column>
          <template #empty>还没有日志，操作资源后会自动记录。</template>
        </el-table>
      </div>

      <PagerFooter
        v-model:page="page"
        :page-size="PAGE_SIZE"
        :total="total"
        :label="`第 ${page} 页 · 每页 ${PAGE_SIZE} 条`"
      />
    </section>

    <el-dialog v-model="detailVisible" title="日志详情" width="560px">
      <div v-if="detail" class="dmeta">
        <span class="dt">{{ detail.time }}</span>
        <el-tag size="small" :type="tagType(detail.type)" effect="plain">{{ detail.type }}</el-tag>
      </div>
      <div v-if="detail" class="dcontent">
        <p v-if="detailView.title" class="dtitle">{{ detailView.title }}</p>
        <template v-for="(section, index) in detailView.sections" :key="index">
          <p v-if="section.label" class="dsection">{{ section.label }}</p>
          <ul v-if="section.rows.length" class="drows">
            <li v-for="(row, rowIndex) in section.rows" :key="rowIndex">{{ row }}</li>
          </ul>
        </template>
      </div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </AppShell>
</template>

<style scoped>
.hint {
  font-size: 11.5px;
  color: var(--mute-2);
}

.dmeta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.dcontent {
  padding: 14px 16px;
  font-size: 13px;
  line-height: 1.7;
  color: var(--ink-2);
  background: var(--surface-2);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
}

.dtitle {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
  color: var(--ink);
}

.dsection {
  margin: 12px 0 0;
  padding-top: 10px;
  font-size: 11.5px;
  font-weight: 600;
  letter-spacing: 0.08em;
  color: var(--brass);
  border-top: 1px dashed var(--line-soft);
}

.drows {
  margin: 6px 0 0;
  padding: 0 0 0 18px;
}

.drows li {
  margin: 0 0 4px;
  font-size: 12.5px;
  color: var(--mute);
}

.drows li::marker {
  color: var(--brass);
}
</style>
