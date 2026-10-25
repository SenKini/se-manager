<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import { deleteResources, listChildren } from '../api'
import type { Resource } from '../types'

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

function goEdit(id: number) {
  close()
  void router.push({ name: 'resource-edit', params: { id } })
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
      <el-table-column label="标题" min-width="160">
        <template #default="{ row }">{{ row.title }}</template>
      </el-table-column>
      <el-table-column label="文件路径" min-width="220">
        <template #default="{ row }"
          ><span class="path">{{ row.file_path ?? '—' }}</span></template
        >
      </el-table-column>
      <el-table-column label="操作" width="140" align="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="goEdit(row.id)">编辑</el-button>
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
