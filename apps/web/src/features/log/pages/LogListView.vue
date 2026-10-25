<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import AppShell from '@/components/AppShell.vue'

import { getLog, listLogs } from '../api'
import type { LogDetail, LogSummary } from '../types'

const PAGE_SIZE = 20
const LEVELS = ['INFO', 'WARN', 'ERROR']

const items = ref<LogSummary[]>([])
const total = ref(0)
const page = ref(1)
const level = ref('')
const keyword = ref('')
const dateFrom = ref('')
const dateTo = ref('')
const loading = ref(false)
const error = ref('')
const selected = ref<LogDetail | null>(null)

let searchTimer: ReturnType<typeof setTimeout> | undefined

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const data = await listLogs({
      page: page.value,
      size: PAGE_SIZE,
      level: level.value || undefined,
      keyword: keyword.value.trim() || undefined,
      date_from: dateFrom.value || undefined,
      date_to: dateTo.value || undefined,
    })
    items.value = data.items
    total.value = data.total
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

async function openDetail(id: number): Promise<void> {
  try {
    selected.value = await getLog(id)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function reset(): void {
  keyword.value = ''
  level.value = ''
  dateFrom.value = ''
  dateTo.value = ''
  page.value = 1
  void load()
}

watch(keyword, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    void load()
  }, 250)
})

watch([level, dateFrom, dateTo], () => {
  page.value = 1
  void load()
})

watch(page, () => {
  void load()
})

onMounted(() => {
  void load()
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>日志</h1>
        <p class="sub">共 {{ total }} 条 · 只追加，不可编辑与删除</p>
      </div>
      <div class="acts">
        <button class="btn" type="button" @click="load">刷新</button>
      </div>
    </header>

    <div class="filters">
      <input v-model="keyword" class="search" type="search" placeholder="搜索日志内容" />
      <select v-model="level" class="sel">
        <option value="">全部级别</option>
        <option v-for="item in LEVELS" :key="item" :value="item">{{ item }}</option>
      </select>
      <input v-model="dateFrom" class="sel" type="date" aria-label="开始日期" />
      <input v-model="dateTo" class="sel" type="date" aria-label="结束日期" />
      <button class="reset" type="button" @click="reset">重置</button>
      <span class="hint fright">内容超过 100 字截断，点「详情」看全文</span>
    </div>

    <div class="content">
      <p v-if="error" class="error">{{ error }}</p>
      <p v-else-if="loading && items.length === 0" class="empty">加载中…</p>
      <p v-else-if="items.length === 0" class="empty">没有匹配的日志。</p>
      <div v-else class="tablewrap">
        <table>
          <colgroup>
            <col style="width: 170px" />
            <col style="width: 100px" />
            <col />
            <col style="width: 96px" />
          </colgroup>
          <thead>
            <tr>
              <th>时间</th>
              <th>级别</th>
              <th>内容摘要</th>
              <th />
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td>
                <span class="dt">{{ item.time }}</span>
              </td>
              <td>
                <span class="badge" :class="item.type.toLowerCase()">{{ item.type }}</span>
              </td>
              <td>
                <span class="summary">{{ item.summary }}</span>
              </td>
              <td>
                <div class="acts-cell">
                  <button class="lnk" type="button" @click="openDetail(item.id)">详情</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="pager">
        <span class="count">第 {{ page }} 页 · 共 {{ total }} 条</span>
        <div class="pages">
          <button class="pg" type="button" :disabled="page <= 1" @click="page = page - 1">
            上一页
          </button>
          <button
            class="pg"
            type="button"
            :disabled="items.length < PAGE_SIZE"
            @click="page = page + 1"
          >
            下一页
          </button>
        </div>
      </div>
    </div>

    <div v-if="selected" class="mask" @click.self="selected = null">
      <section class="dialog">
        <header class="dhead">
          <h2>日志详情</h2>
          <button class="lnk" type="button" @click="selected = null">关闭</button>
        </header>
        <p class="dmeta">
          <span class="dt">{{ selected.time }}</span>
          <span class="badge" :class="selected.type.toLowerCase()">{{ selected.type }}</span>
        </p>
        <p class="dcontent">{{ selected.content }}</p>
      </section>
    </div>
  </AppShell>
</template>

<style scoped>
.hint {
  font-size: 11.5px;
  color: var(--mute-2);
}

.summary {
  display: block;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  color: var(--ink-2);
}

.badge {
  display: inline-block;
  padding: 1px 6px;
  font-family: var(--font-mono);
  font-size: 10.5px;
  border-radius: 3px;
}

.badge.info {
  color: var(--mute);
  background: var(--surface-3);
}

.badge.warn {
  color: var(--amber);
  background: #fbf1dc;
}

.badge.error {
  color: var(--clay);
  background: #fbeae4;
}

.mask {
  position: fixed;
  inset: 0;
  display: grid;
  place-items: center;
  background: rgb(34 31 25 / 32%);
}

.dialog {
  width: min(680px, 86vw);
  padding: 18px 20px 22px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--surface);
  box-shadow: var(--shadow-md);
}

.dhead {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.dhead h2 {
  font-size: 16px;
}

.dmeta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 8px 0 12px;
}

.dcontent {
  margin: 0;
  max-height: 50vh;
  overflow: auto;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
