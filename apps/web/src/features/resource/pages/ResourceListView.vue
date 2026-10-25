<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'

import ExportButton from '@/components/ExportButton.vue'
import { listOptions } from '@/features/dictionary/api'
import { exportPath } from '@/features/impexp/api'
import { RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'
import { deleteResources, listResources } from '../api'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import ResourceChildrenDialog from '../components/ResourceChildrenDialog.vue'
import type { DictNode } from '@/features/dictionary/types'
import type { Resource } from '../types'

const PAGE_SIZE = 20

const router = useRouter()
const items = ref<Resource[]>([])
const types = ref<DictNode[]>([])
const total = ref(0)
const page = ref(1)
const typeId = ref<number | null>(null)
const keyword = ref('')
const view = ref<'table' | 'cards'>('table')
const loading = ref(false)
const error = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
let timer: ReturnType<typeof setTimeout> | undefined

async function load() {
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

async function loadTypes() {
  try {
    types.value = await listOptions(RESOURCE_TYPE_ROOT_ID)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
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

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([typeId, page], applyFilter)
onMounted(() => {
  void loadTypes()
  void load()
})

const childrenVisible = ref(false)
const childrenParent = ref<Resource | null>(null)

const goNew = () => router.push({ name: 'resource-new' })
const goEdit = (id: number) => router.push({ name: 'resource-edit', params: { id } })

function openChildren(row: Resource) {
  childrenParent.value = row
  childrenVisible.value = true
}

async function remove(row: Resource) {
  try {
    await ElMessageBox.confirm(
      '确定删除「' +
        row.code +
        ' ' +
        row.title +
        '」吗？其二级资源与扩展值会一并删除，磁盘文件保留。',
      '删除资源',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    const result = await deleteResources([row.id])
    const cascaded = result.cascaded.length
    ElMessage.success(cascaded ? '已删除，连带 ' + cascaded + ' 条二级' : '已删除')
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>资源</h1>
        <p class="sub">共 {{ total }} 条一级资源</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <ExportButton
          :path="
            exportPath('resource', {
              keyword: keyword.trim() || undefined,
              type_id: typeId ?? undefined,
            })
          "
        />
        <el-button type="primary" @click="goNew">新增资源</el-button>
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索标题 / 别名 / 编号" clearable />
      <el-select v-model="typeId" style="width: 140px" placeholder="全部类型" clearable>
        <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
      </el-select>
      <el-button link type="primary" @click="reset">重置</el-button>
      <div class="fright">
        <el-radio-group v-model="view" class="seg" size="small">
          <el-radio-button value="table">列表</el-radio-button>
          <el-radio-button value="cards">卡片</el-radio-button>
        </el-radio-group>
      </div>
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
      <div v-else-if="view === 'table'" class="tablewrap">
        <el-table :data="items" height="100%" row-key="id">
          <el-table-column label="编号" width="150">
            <template #default="{ row }"
              ><span class="code">{{ row.code }}</span></template
            >
          </el-table-column>
          <el-table-column label="标题 / 别名" min-width="220">
            <template #default="{ row }">
              <div class="t1">{{ row.title }}</div>
              <div v-if="row.alias" class="t2">{{ row.alias }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="96">
            <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="作者" width="120">
            <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="修正" width="100">
            <template #default="{ row }">{{ row.correction_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="日期" width="110">
            <template #default="{ row }"
              ><span class="dt">{{ row.date ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="操作" width="170" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="goEdit(row.id)">编辑</el-button>
              <el-button link type="primary" @click="openChildren(row)">二级</el-button>
              <el-button link type="danger" @click="remove(row)">删除</el-button>
            </template>
          </el-table-column>
          <template #empty>还没有资源，点右上角「新增资源」开始。</template>
        </el-table>
      </div>
      <ResourceCardGrid v-else class="cards-view" :items="items" @open="goEdit" />

      <footer class="pager">
        <span class="count">第 {{ page }} / {{ totalPages }} 页 · 每页 {{ PAGE_SIZE }} 条</span>
        <el-pagination
          v-model:current-page="page"
          class="pages"
          layout="prev, pager, next"
          :page-size="PAGE_SIZE"
          :total="total"
          :pager-count="5"
          background
        />
      </footer>
    </section>

    <ResourceChildrenDialog
      v-model:visible="childrenVisible"
      :parent="childrenParent"
      @changed="load"
    />
  </AppShell>
</template>

<style scoped>
.cards-view {
  flex: 1;
}
</style>
