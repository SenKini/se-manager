<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID } from '@/features/dictionary/types'
import { deleteResources, getResource, listChildren, openResource, updateResource } from '../api'
import ChildItemDialog from '../components/ChildItemDialog.vue'
import ResourceBatchDialog from '../components/ResourceBatchDialog.vue'
import { extrasToInput } from '../form'
import { flatTypeOptions } from '../typeOptions'
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import type { ChildItemDraft, Resource } from '../types'

const route = useRoute()
const router = useRouter()

const parent = ref<Resource | null>(null)
const children = ref<Resource[]>([])
const roots = ref<DictNode[]>([])
const corrections = ref<DictNode[]>([])
const authors = ref<AuthorOption[]>([])
const loading = ref(false)
const error = ref('')
const keyword = ref('')
const typeId = ref<number | null>(null)
const selected = ref<Resource[]>([])
const batchVisible = ref(false)
const editing = ref<Resource | null>(null)
const editVisible = ref(false)
const editDraft = ref<ChildItemDraft | null>(null)

const parentId = computed(() => Number(route.params.id))
const typeOptions = computed(() => flatTypeOptions(roots.value))
const items = computed(() => {
  const text = keyword.value.trim().toLowerCase()
  return children.value.filter((row) => {
    if (typeId.value !== null && row.type_id !== typeId.value) return false
    if (!text) return true
    return [row.code, row.title, row.alias ?? '', row.remark ?? ''].some((value) =>
      value.toLowerCase().includes(text),
    )
  })
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [parentData, data] = await Promise.all([
      getResource(parentId.value),
      listChildren(parentId.value),
    ])
    parent.value = parentData
    children.value = data.items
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

watch(keyword, () => {
  selected.value = []
})

function reset() {
  keyword.value = ''
  typeId.value = null
  selected.value = []
}

const back = () => router.push({ name: 'resources' })
const goNewChild = () =>
  router.push({ name: 'resource-new', query: { parent_id: String(parentId.value) } })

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

function openEdit(child: Resource) {
  editing.value = child
  editDraft.value = {
    title: child.title,
    alias: child.alias,
    type_id: child.type_id,
    correction_id: child.correction_id,
    date: child.date,
    cover_path: child.cover_path,
    remark: child.remark,
    extras: Object.fromEntries(
      (child.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
    ),
  }
  editVisible.value = true
}

async function saveEdit(draft: ChildItemDraft) {
  const child = editing.value
  if (!child) return
  try {
    await updateResource(child.id, {
      title: draft.title,
      alias: draft.alias,
      type_id: draft.type_id,
      correction_id: draft.correction_id,
      date: draft.date,
      cover_path: draft.cover_path,
      remark: draft.remark,
      extras: extrasToInput(draft.extras),
    })
    ElMessage.success('已保存')
    editVisible.value = false
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function openFile(child: Resource) {
  try {
    await openResource(child.id)
  } catch (cause) {
    ElMessage.error(cause instanceof Error ? cause.message : String(cause))
  }
}

async function remove(child: Resource) {
  try {
    await ElMessageBox.confirm(
      '确定删除二级资源「' +
        child.code +
        ' ' +
        child.title +
        '」吗？只删除库内记录，磁盘文件保留。',
      '删除二级资源',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await deleteResources([child.id])
    ElMessage.success('已删除')
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

watch(
  () => route.params.id,
  () => {
    selected.value = []
    void load()
  },
)

onMounted(() => {
  void loadOptions()
  void load()
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>二级资源</h1>
        <p class="sub">
          <template v-if="parent">
            {{ parent.code }} {{ parent.title }} · 共 {{ children.length }} 条二级资源
          </template>
          <template v-else>共 {{ children.length }} 条二级资源</template>
        </p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <el-button @click="back">返回资源列表</el-button>
        <el-button type="primary" @click="goNewChild">新增二级</el-button>
      </div>
    </header>

    <section class="filters">
      <el-input v-model="keyword" class="search" placeholder="搜索编号 / 标题 / 备注" clearable />
      <el-select v-model="typeId" style="width: 150px" placeholder="全部类型" clearable>
        <el-option
          v-for="option in typeOptions"
          :key="option.id"
          :label="option.label"
          :value="option.id"
        />
      </el-select>
      <el-button link type="primary" @click="reset">重置</el-button>
      <div class="fright">
        <el-button v-if="selected.length > 0" data-test="open-child-batch" @click="openBatchFill">
          批量填写（已选 {{ selected.length }} 条）
        </el-button>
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
      <div v-else class="tablewrap">
        <el-table :data="items" height="100%" row-key="id" @selection-change="onSelection">
          <el-table-column type="selection" width="44" />
          <el-table-column label="编号" width="150">
            <template #default="{ row }"
              ><span class="code">{{ row.code }}</span></template
            >
          </el-table-column>
          <el-table-column label="标题" min-width="200">
            <template #default="{ row }">
              <div class="t1">{{ row.title }}</div>
              <div v-if="row.alias" class="t2">{{ row.alias }}</div>
            </template>
          </el-table-column>
          <el-table-column label="类型" width="130">
            <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="作者" width="120">
            <template #default="{ row }">{{ row.author_name ?? '—' }}</template>
          </el-table-column>
          <el-table-column label="日期" width="110">
            <template #default="{ row }"
              ><span class="dt">{{ row.date ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="文件路径" min-width="180">
            <template #default="{ row }"
              ><span class="path">{{ row.file_path ?? '—' }}</span></template
            >
          </el-table-column>
          <el-table-column label="操作" width="190" fixed="right" align="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openFile(row)">打开</el-button>
              <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
              <el-button link type="danger" @click="remove(row)">删除</el-button>
            </template>
          </el-table-column>
          <template #empty>这个一级资源还没有二级条目，点右上角「新增二级」添加。</template>
        </el-table>
      </div>

      <div v-if="selected.length > 0" class="batchbar">
        <span>已选 {{ selected.length }} 项</span>
        <el-button link @click="selected = []">取消选择</el-button>
        <el-button size="small" type="primary" plain @click="openBatchFill"> 批量填写 </el-button>
        <span class="dim">只写入填写的字段，留空项保持原值</span>
      </div>
    </section>

    <ChildItemDialog
      v-model:visible="editVisible"
      heading="编辑二级资源"
      :parent-type-id="parent?.type_id ?? null"
      :type-id="editing?.type_id ?? null"
      :type-label="editing?.type_label ?? null"
      :draft="editDraft"
      @save="saveEdit"
    />

    <ResourceBatchDialog
      v-model:visible="batchVisible"
      :ids="selected.map((row) => row.id)"
      :type-options="[]"
      :author-options="authors"
      :correction-options="corrections"
      :show-type="false"
      @applied="onBatchApplied"
    />
  </AppShell>
</template>

<style scoped>
.path {
  color: var(--ink-2);
  font-family: var(--mono);
  font-size: 12px;
  word-break: break-all;
}
</style>
