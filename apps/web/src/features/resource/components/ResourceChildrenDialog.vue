<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import { deleteResources, listChildren, openResource, updateResource } from '../api'
import ChildItemDialog from './ChildItemDialog.vue'
import type { ChildItemDraft, Resource } from '../types'

const props = defineProps<{
  visible: boolean
  parent: Resource | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  changed: []
}>()

const router = useRouter()
const children = ref<Resource[]>([])
const loading = ref(false)
const error = ref('')
const editing = ref<Resource | null>(null)
const editVisible = ref(false)
const editDraft = ref<ChildItemDraft | null>(null)

async function load() {
  const parent = props.parent
  if (!parent) return
  loading.value = true
  error.value = ''
  try {
    const data = await listChildren(parent.id)
    children.value = data.items
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

function close() {
  emit('update:visible', false)
}

function goNewChild() {
  const parent = props.parent
  if (!parent) return
  close()
  void router.push({ name: 'resource-new', query: { parent_id: String(parent.id) } })
}

function openEdit(child: Resource) {
  editing.value = child
  editDraft.value = {
    title: child.title,
    type_id: child.type_id,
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
    editVisible.value = false
    await load()
    emit('changed')
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function openFile(child: Resource) {
  try {
    await openResource(child.id)
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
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
    emit('changed')
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

watch(
  () => props.visible,
  (open) => {
    if (open) void load()
  },
  { immediate: true },
)
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="parent ? '二级资源 · ' + parent.code : '二级资源'"
    width="760px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="hint">二级资源不占资源列表行，只在这个弹窗里维护。</p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-table v-loading="loading" :data="children" row-key="id" max-height="360">
      <el-table-column label="编号" width="150">
        <template #default="{ row }"
          ><span class="code">{{ row.code }}</span></template
        >
      </el-table-column>
      <el-table-column label="标题" min-width="140">
        <template #default="{ row }">{{ row.title }}</template>
      </el-table-column>
      <el-table-column label="类型" width="110">
        <template #default="{ row }">{{ row.type_label ?? '—' }}</template>
      </el-table-column>
      <el-table-column label="文件路径" min-width="180">
        <template #default="{ row }"
          ><span class="path">{{ row.file_path ?? '—' }}</span></template
        >
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right" align="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openFile(row)">打开</el-button>
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
      <template #empty>还没有二级资源，点右下角「新增二级」添加。</template>
    </el-table>
    <template #footer>
      <el-button @click="close">关闭</el-button>
      <el-button type="primary" @click="goNewChild">新增二级</el-button>
    </template>
  </el-dialog>

  <ChildItemDialog
    v-model:visible="editVisible"
    heading="编辑二级资源"
    :parent-type-id="parent?.type_id ?? editing?.type_id ?? null"
    :type-id="editing?.type_id ?? null"
    :type-label="editing?.type_label ?? null"
    :draft="editDraft"
    @save="saveEdit"
  />
</template>

<style scoped>
.hint {
  margin: 0 0 12px;
  color: var(--mute);
  font-size: 12px;
}
.error {
  margin-bottom: 12px;
}
.path {
  color: var(--ink-2);
  font-family: var(--mono);
  font-size: 12px;
  word-break: break-all;
}
</style>
