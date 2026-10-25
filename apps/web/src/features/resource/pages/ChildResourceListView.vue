<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import PagerFooter from '@/components/PagerFooter.vue'
import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID, type DictNode } from '@/features/dictionary/types'
import { flatTypeOptions, typeLabelOf } from '../typeOptions'
import {
  deleteResources,
  getResource,
  listChildResources,
  openResource,
  updateResource,
} from '../api'
import ChildItemDialog from '../components/ChildItemDialog.vue'
import ResourceBatchDialog from '../components/ResourceBatchDialog.vue'
import type { AuthorOption } from '@/features/author/types'
import type { ChildItemDraft, Resource } from '../types'

const PAGE_SIZE = 20

const router = useRouter()
const items = ref<Resource[]>([])
const roots = ref<DictNode[]>([])
const corrections = ref<DictNode[]>([])
const authors = ref<AuthorOption[]>([])
const total = ref(0)
const page = ref(1)
const typeId = ref<number | null>(null)
const authorId = ref<number | null>(null)
const keyword = ref('')
const loading = ref(false)
const error = ref('')
const selected = ref<Resource[]>([])
const batchVisible = ref(false)
const dialogVisible = ref(false)
const editing = ref<Resource | null>(null)
const editDraft = ref<ChildItemDraft | null>(null)

let timer: ReturnType<typeof setTimeout> | undefined

const types = computed(() => flatTypeOptions(roots.value))

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listChildResources({
      page: page.value,
      size: PAGE_SIZE,
      type_id: typeId.value ?? undefined,
      author_id: authorId.value ?? undefined,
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

async function loadOptions() {
  try {
    const [tree, correctionList, authorList] = await Promise.all([
      fetchTree(),
      listOptions(RESOURCE_CORRECTION_ROOT_ID),
      listAuthorOptions(),
    ])
    roots.value = tree.roots
    corrections.value = correctionList
    authors.value = authorList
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
  authorId.value = null
  page.value = 1
  void load()
}

watch(keyword, () => {
  clearTimeout(timer)
  timer = setTimeout(applyFilter, 250)
})
watch([typeId, authorId, page], applyFilter)
onMounted(() => {
  void loadOptions()
  void load()
})

function typeLabel(row: Resource): string {
  return typeLabelOf(roots.value, row.type_id)
}

function onSelection(rows: Resource[]) {
  selected.value = rows
}

function openBatchFill() {
  if (selected.value.length === 0) return
  batchVisible.value = true
}

function onBatchApplied() {
  selected.value = []
  void load()
}

async function openFile(row: Resource) {
  try {
    await openResource(row.id)
  } catch (cause) {
    ElMessage.error(cause instanceof Error ? cause.message : String(cause))
  }
}

async function openEdit(row: Resource) {
  editDraft.value = null
  editing.value = row
  dialogVisible.value = true
  try {
    const detail = await getResource(row.id)
    editDraft.value = {
      title: detail.title,
      type_id: detail.type_id,
      date: detail.date,
      cover_path: detail.cover_path,
      remark: detail.remark,
      extras: Object.fromEntries(
        (detail.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
      ),
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function saveChild(draft: ChildItemDraft) {
  if (!editing.value) return
  try {
    await updateResource(editing.value.id, {
      title: draft.title,
      type_id: draft.type_id,
      date: draft.date,
      cover_path: draft.cover_path,
      remark: draft.remark,
      extras: Object.entries(draft.extras).map(([fieldId, value]) => ({
        field_id: Number(fieldId),
        value: value.trim() ? value.trim() : null,
      })),
    })
    ElMessage.success('已保存')
    dialogVisible.value = false
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function remove(row: Resource) {
  try {
    await ElMessageBox.confirm(
      '确定删除「' + row.code + ' ' + row.title + '」吗？该二级资源与扩展值会一并删除。',
      '删除二级资源',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await deleteResources([row.id])
    ElMessage.success('已删除')
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function backToResources() {
  void router.push({ name: 'resources' })
}
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>二级资源</h1>
        <p class="sub">共 {{ total }} 条 · 类型、作者默认继承上级资源</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <el-button @click="backToResources">返回资源</el-button>
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索标题 / 别名 / 编号" clearable />
      <el-select v-model="typeId" style="width: 160px" placeholder="全部类型" clearable>
        <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
      </el-select>
      <el-select
        v-model="authorId"
        style="width: 150px"
        placeholder="全部作者"
        filterable
        clearable
      >
        <el-option
          v-for="author in authors"
          :key="author.id"
          :label="author.name"
          :value="author.id"
        />
      </el-select>
      <el-button link type="primary" @click="reset">重置</el-button>
    </section>

    <section class="content">
      <el-alert
        v-if="error"
        class="notice"
        :title="error"
        type="error"
        :closable="false"
        show-icon
      />
      <div v-if="selected.length > 0" class="batchbar">
        <span>已选 {{ selected.length }} 条</span>
        <el-button @click="selected = []">取消选择</el-button>
        <el-button type="primary" data-test="batch-fill" @click="openBatchFill">
          批量填写
        </el-button>
        <span class="dim">类型继承上级，只能修改作者、修正情况与日期</span>
      </div>

      <div class="tablewrap">
        <el-table
          v-loading="loading"
          :data="items"
          height="100%"
          row-key="id"
          @selection-change="onSelection"
        >
          <el-table-column type="selection" width="44" />
          <el-table-column label="编号" width="150">
            <template #default="{ row }"
              ><span class="code">{{ row.code }}</span></template
            >
          </el-table-column>
          <el-table-column label="标题 / 上级" min-width="220">
            <template #default="{ row }">
              <span class="t1">{{ row.title }}</span>
              <div class="t2">上级：{{ row.parent_code ?? '—' }} {{ row.parent_title ?? '' }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="120">
            <template #default="{ row }">{{ typeLabel(row) }}</template>
          </el-table-column>
          <el-table-column label="作者" width="130">
            <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="日期" width="110">
            <template #default="{ row }"
              ><span class="dt">{{ row.date ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="操作" width="200" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openFile(row)">打开</el-button>
              <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" @click="remove(row)">删除</el-button>
            </template>
          </el-table-column>
          <template #empty>还没有二级资源，去归档页勾选二级条目或在资源页新增。</template>
        </el-table>
      </div>

      <PagerFooter v-model:page="page" :page-size="PAGE_SIZE" :total="total" />
    </section>

    <ResourceBatchDialog
      v-model:visible="batchVisible"
      :ids="selected.map((row) => row.id)"
      :type-options="roots"
      :author-options="authors"
      :correction-options="corrections"
      :show-type="false"
      @applied="onBatchApplied"
    />

    <ChildItemDialog
      v-model:visible="dialogVisible"
      heading="编辑二级资源"
      :parent-type-id="editing?.parent_type_id ?? null"
      :type-id="editing?.type_id ?? null"
      :type-label="editing?.type_label ?? null"
      :draft="editDraft"
      @save="saveChild"
    />
  </AppShell>
</template>
