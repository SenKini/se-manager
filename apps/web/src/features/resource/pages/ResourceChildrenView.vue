<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID } from '@/features/dictionary/types'
import { deleteResources, getResource, listChildren, openResource } from '../api'
import ResourceBatchDialog from '../components/ResourceBatchDialog.vue'
import ResourceCardGrid from '../components/ResourceCardGrid.vue'
import ResourceChildTable from '../components/ResourceChildTable.vue'
import { FILE_TYPE_FILE } from '../fileTypes'
import { flatTypeOptions, typeHasChildren } from '../typeOptions'
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import type { Resource } from '../types'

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
const view = ref<'table' | 'cards'>('table')

const parentId = computed(() => Number(route.params.id))
/** 父级本身是单个文件时不产生二级资源（R-014）。 */
const parentIsFile = computed(() => parent.value?.file_type_id === FILE_TYPE_FILE)
/** 仅当一级资源类型拥有二级类型时才允许新增二级资源。 */
const parentHasChildTypes = computed(() =>
  typeHasChildren(roots.value, parent.value?.type_id ?? null),
)
/** 「新增二级」入口：类型下有二级类型，且父级不是单个文件。 */
const canAddChild = computed(() => !parentIsFile.value && parentHasChildTypes.value)
/** 没有入口时的原因，按父级是文件 / 类型没二级类型分开说。 */
const childTip = computed(() =>
  parentIsFile.value
    ? '该一级资源是单个文件，不支持二级资源'
    : '该资源类型没有二级类型，不支持二级资源',
)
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

/** 卡片视图的空态：一条二级都没有和筛不到结果是两回事。 */
const emptyText = computed(() =>
  children.value.length === 0
    ? '这个一级资源还没有二级条目，点右上角「新增二级」添加。'
    : '没有匹配的二级资源，调整筛选或点「重置」',
)

// 卡片视图没有勾选语义，切过去就清掉表格里的选择，避免批量操作作用在看不见的行上。
watch(view, () => {
  selected.value = []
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

const openEdit = (id: number) => router.push({ name: 'resource-edit', params: { id: String(id) } })
const cardEvents = { onOpen: openFile, onEdit: openEdit, onRemove: remove }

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
        '」吗？库内记录与扩展值会删除，数据目录内的文件也会同步删除。',
      '删除二级资源',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    const result = await deleteResources([child.id])
    const parts = ['已删除']
    if (result.files_deleted.length) parts.push('删除文件 ' + result.files_deleted.length + ' 个')
    if (result.files_skipped.length) parts.push('跳过文件 ' + result.files_skipped.length + ' 个')
    ElMessage.success(parts.join('，'))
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
        <el-button v-if="canAddChild" type="primary" data-test="new-child" @click="goNewChild">
          新增二级
        </el-button>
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
        <el-radio-group v-model="view" class="seg" size="small">
          <el-radio-button value="table">列表</el-radio-button>
          <el-radio-button value="cards">卡片</el-radio-button>
        </el-radio-group>
        <el-button
          v-if="view === 'table' && selected.length > 0"
          data-test="open-child-batch"
          @click="openBatchFill"
        >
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
      <el-alert
        v-if="!canAddChild"
        data-test="file-parent-tip"
        type="info"
        :closable="false"
        show-icon
        :title="childTip"
      />
      <div v-if="!error" class="tablewrap" :class="{ stacked: view === 'cards' }">
        <ResourceChildTable
          v-if="view === 'table'"
          :items="items"
          @selection-change="onSelection"
          @open="openFile"
          @edit="openEdit"
          @remove="remove"
        />
        <ResourceCardGrid v-else :items="items" :empty="emptyText" v-bind="cardEvents" />
      </div>

      <div v-if="view === 'table' && selected.length > 0" class="batchbar">
        <span>已选 {{ selected.length }} 项</span>
        <el-button link @click="selected = []">取消选择</el-button>
        <el-button size="small" type="primary" plain @click="openBatchFill"> 批量填写 </el-button>
        <span class="dim">只写入填写的字段，留空项保持原值</span>
      </div>
    </section>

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
/* 视图切换与批量入口并排，批量入口只在列表视图出现 */
.fright {
  display: flex;
  align-items: center;
  gap: 9px;
}

/* 卡片区靠 flex:1 拿确定高度才能自己滚动，父级必须是竖向 flex */
.tablewrap.stacked {
  display: flex;
  flex-direction: column;
}
</style>
