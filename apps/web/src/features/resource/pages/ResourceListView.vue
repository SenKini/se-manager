<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'

import { listResourceTypes, listResources } from '../api'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import type { Resource, ResourceTypeOption } from '../types'

const PAGE_SIZE = 20

const router = useRouter()
const items = ref<Resource[]>([])
const types = ref<ResourceTypeOption[]>([])
const total = ref(0)
const page = ref(1)
const keyword = ref('')
const typeId = ref<number | null>(null)
const view = ref<'table' | 'cards'>('table')
const loading = ref(false)
const error = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
const pageNumbers = computed(() => {
  const start = Math.max(1, Math.min(page.value - 2, totalPages.value - 4))
  const end = Math.min(totalPages.value, start + 4)
  return Array.from({ length: end - start + 1 }, (_, index) => start + index)
})

let searchTimer: ReturnType<typeof setTimeout> | undefined

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const data = await listResources({
      page: page.value,
      size: PAGE_SIZE,
      type_id: typeId.value ?? undefined,
      keyword: keyword.value.trim() || undefined,
    })
    items.value = data.items
    total.value = data.total
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

async function loadTypes(): Promise<void> {
  try {
    types.value = await listResourceTypes()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function reset(): void {
  keyword.value = ''
  typeId.value = null
  page.value = 1
  void load()
}

function goTo(target: number): void {
  page.value = target
}

function edit(id: number): void {
  void router.push({ name: 'resource-edit', params: { id } })
}

watch(keyword, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    page.value = 1
    void load()
  }, 250)
})

watch(typeId, () => {
  page.value = 1
  void load()
})

watch(page, () => {
  void load()
})

onMounted(() => {
  void load()
  void loadTypes()
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>资源</h1>
        <p class="sub">共 {{ total }} 条一级资源</p>
      </div>
      <div class="acts">
        <button class="btn" type="button" @click="load">刷新</button>
        <RouterLink class="btn btn-primary" to="/resources/new">新增资源</RouterLink>
      </div>
    </header>

    <div class="filters">
      <input v-model="keyword" class="search" type="search" placeholder="搜索标题 / 别名 / 编号" />
      <select v-model="typeId" class="sel">
        <option :value="null">全部类型</option>
        <option v-for="type in types" :key="type.id" :value="type.id">{{ type.label }}</option>
      </select>
      <button class="reset" type="button" @click="reset">重置</button>
      <div class="fright">
        <div class="seg">
          <button type="button" :class="{ on: view === 'table' }" @click="view = 'table'">
            列表
          </button>
          <button type="button" :class="{ on: view === 'cards' }" @click="view = 'cards'">
            卡片
          </button>
        </div>
      </div>
    </div>

    <div class="content">
      <p v-if="error" class="error">{{ error }}</p>
      <p v-else-if="loading && items.length === 0" class="empty">加载中…</p>
      <p v-else-if="items.length === 0" class="empty">还没有资源，点右上角「新增资源」开始。</p>
      <div v-else-if="view === 'table'" class="tablewrap">
        <table>
          <colgroup>
            <col style="width: 150px" />
            <col />
            <col style="width: 96px" />
            <col style="width: 120px" />
            <col style="width: 100px" />
            <col style="width: 110px" />
            <col style="width: 96px" />
          </colgroup>
          <thead>
            <tr>
              <th>编号</th>
              <th>标题 · 别名</th>
              <th>资源类型</th>
              <th>作者</th>
              <th>修正情况</th>
              <th>日期</th>
              <th />
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td>
                <span class="code">{{ item.code }}</span>
              </td>
              <td>
                <div class="t1">{{ item.title }}</div>
                <div class="t2">{{ item.alias ?? '—' }}</div>
              </td>
              <td>{{ item.type_label ?? '未分类' }}</td>
              <td>{{ item.author_name ?? '—' }}</td>
              <td>{{ item.correction_label ?? '—' }}</td>
              <td>
                <span class="dt">{{ item.date ?? '—' }}</span>
              </td>
              <td>
                <div class="acts-cell">
                  <button class="lnk" type="button" @click="edit(item.id)">编辑</button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <ResourceCardGrid v-else :items="items" @open="edit" />

      <div class="pager">
        <span class="count">第 {{ page }} / {{ totalPages }} 页</span>
        <div class="pages">
          <button class="pg" type="button" :disabled="page <= 1" @click="goTo(page - 1)">
            上一页
          </button>
          <button
            v-for="number in pageNumbers"
            :key="number"
            class="pg"
            type="button"
            :class="{ on: number === page }"
            @click="goTo(number)"
          >
            {{ number }}
          </button>
          <button class="pg" type="button" :disabled="page >= totalPages" @click="goTo(page + 1)">
            下一页
          </button>
        </div>
      </div>
    </div>
  </AppShell>
</template>
