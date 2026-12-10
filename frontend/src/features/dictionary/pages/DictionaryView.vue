<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import AppShell from '@/components/AppShell.vue'

import { deleteItems, fetchTree } from '../api'
import DictItemDialog from '../components/DictItemDialog.vue'
import DictTree from '../components/DictTree.vue'
import {
  DICT_DEPTH_ITEM,
  DICT_DEPTH_SUB,
  type DictNode,
  type DictTree as DictTreeData,
  type SkippedItem,
} from '../types'

const roots = ref<DictNode[]>([])
const count = ref(0)
const selectedId = ref<number | null>(null)
const loading = ref(false)
const error = ref('')
const dialogVisible = ref(false)
const editing = ref<DictNode | null>(null)
const dialogParentId = ref(0)
const skipped = ref<SkippedItem[]>([])
const picked = ref<DictNode[]>([])

function findNode(nodes: DictNode[], id: number | null): DictNode | null {
  if (id === null) return null
  for (const node of nodes) {
    if (node.id === id) return node
    const child = findNode(node.children, id)
    if (child) return child
  }
  return null
}

const selected = computed(() => findNode(roots.value, selectedId.value))
const rows = computed<DictNode[]>(() => {
  const node = selected.value
  if (!node) return []
  return node.children
})
const selectedIsRoot = computed(() => selected.value !== null && selected.value.parent_id === null)
const subtitle = computed(() => `${count.value} 大类 · 当前 ${rows.value.length} 项`)

async function load(keep = true) {
  loading.value = true
  error.value = ''
  try {
    const data: DictTreeData = await fetchTree()
    roots.value = data.roots
    count.value = data.count
    if (!keep || findNode(data.roots, selectedId.value) === null) {
      selectedId.value = data.roots[0]?.id ?? null
    }
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    loading.value = false
  }
}

function selectNode(node: DictNode) {
  selectedId.value = node.id
  picked.value = []
  skipped.value = []
}

function openCreate() {
  editing.value = null
  dialogParentId.value = selected.value?.id ?? roots.value[0]?.id ?? 0
  dialogVisible.value = true
}

function openCreateChild(row: DictNode) {
  editing.value = null
  dialogParentId.value = row.id
  dialogVisible.value = true
}

function openEdit(row: DictNode) {
  editing.value = row
  dialogVisible.value = true
}

function onPicked(values: DictNode[]) {
  picked.value = values
}

async function removeSelected() {
  if (!picked.value.length) return
  error.value = ''
  try {
    const result = await deleteItems(picked.value.map((item) => item.id))
    skipped.value = result.skipped
    picked.value = []
    if (result.deleted.length) {
      ElMessage.success(`已删除 ${result.deleted.length} 项`)
    }
    await load()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

function removeOne(row: DictNode) {
  picked.value = [row]
  void removeSelected()
}

function attribute(row: DictNode) {
  return row.builtin ? '内置' : row.depth === DICT_DEPTH_ITEM ? '自定义' : '三级'
}

onMounted(() => {
  void load(false)
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>字典</h1>
        <p class="sub">{{ subtitle }}</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load()">刷新</el-button>
        <el-button type="primary" :disabled="!selected" @click="openCreate">新增字典项</el-button>
      </div>
    </header>

    <div class="workspace">
      <section class="panel">
        <div class="panel-head">
          <h3>大类</h3>
          <span class="count">{{ count }}</span>
        </div>
        <DictTree :roots="roots" :selected-id="selectedId" @select="selectNode" />
      </section>

      <section class="panel">
        <div class="panel-head">
          <h3>{{ selected?.label ?? '未选择' }}</h3>
          <span class="count">共 {{ rows.length }} 项</span>
          <div class="right">
            <span v-if="!selectedIsRoot && selected" class="hint">三级为叶子，不能再加子项</span>
          </div>
        </div>

        <div v-if="error" class="alert-wrap">
          <el-alert :title="error" type="error" :closable="false" show-icon />
        </div>

        <div class="batchbar">
          <span>已选 {{ picked.length }} 项</span>
          <span class="hint">删除时逐项校验引用，被引用的项会跳过并提示</span>
          <div class="right">
            <el-button
              type="danger"
              size="small"
              :disabled="picked.length === 0"
              @click="removeSelected"
            >
              批量删除
            </el-button>
            <el-button size="small" :disabled="picked.length === 0" @click="picked = []">
              取消选择
            </el-button>
          </div>
        </div>

        <div v-if="skipped.length" class="alert-wrap">
          <el-alert type="warning" :closable="false" show-icon title="以下字典项被跳过">
            <div v-for="item in skipped" :key="item.id" class="skip">
              {{ item.label || item.id }}：{{ item.reason }}
            </div>
          </el-alert>
        </div>

        <div class="panel-body">
          <el-table
            v-auto-fit-columns
            :data="rows"
            height="100%"
            row-key="id"
            @selection-change="onPicked"
          >
            <el-table-column type="selection" width="40" />
            <el-table-column label="key" width="118" class-name="mono-cell">
              <template #default="{ row }"
                ><span class="mono">{{ row.key || '—' }}</span></template
              >
            </el-table-column>
            <el-table-column label="value" width="122" class-name="mono-cell">
              <template #default="{ row }"
                ><span class="mono">{{ row.value || '—' }}</span></template
              >
            </el-table-column>
            <el-table-column label="标签" min-width="96">
              <template #default="{ row }">{{ row.label }}</template>
            </el-table-column>
            <el-table-column label="属性" width="56">
              <template #default="{ row }">
                <el-tag size="small" effect="plain" :type="row.builtin ? 'info' : 'warning'">
                  {{ attribute(row) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="子项" width="48">
              <template #default="{ row }">{{ row.children.length }}</template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="200"
              fixed="right"
              align="right"
              class-name="ops-cell"
            >
              <template #default="{ row }">
                <el-button link type="primary" @click="openEdit(row)">改标签</el-button>
                <el-button
                  v-if="row.depth < DICT_DEPTH_SUB"
                  link
                  type="primary"
                  data-test="add-child"
                  @click="openCreateChild(row)"
                >
                  {{ row.depth === DICT_DEPTH_ITEM ? '新增三级' : '新增二级' }}
                </el-button>
                <el-button link type="danger" @click="removeOne(row)">删除</el-button>
              </template>
            </el-table-column>
            <template #empty>该大类下还没有字典项，点右上角「新增字典项」添加。</template>
          </el-table>
        </div>

        <footer class="panel-foot">
          <span class="hint">
            被资源、目录配置、下载记录、作者类型引用，或名下仍有扩展字段定义的字典项不可删除。
          </span>
        </footer>
      </section>
    </div>

    <DictItemDialog
      v-model:visible="dialogVisible"
      :item="editing"
      :parent-id="dialogParentId"
      :parent-depth="findNode(roots, dialogParentId)?.depth ?? null"
      :parent-label="findNode(roots, dialogParentId)?.label ?? selected?.label ?? ''"
      @saved="load()"
    />
  </AppShell>
</template>

<style scoped>
/* key / value 是定长标识（如 undownloaded），单行省略，避免折行把整行文字挤得上下错位。
   不能用 display: block 改 .mono，否则树形展开箭头会与文字分到两行。 */
:deep(.mono-cell .cell) {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

/* 操作列按钮排成一行，避免「新增三级」把「删除」挤到第二行。 */
:deep(.ops-cell .cell) {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  white-space: nowrap;
}

:deep(.ops-cell .el-button + .el-button) {
  margin-left: 0;
}

.skip {
  font-size: 11.5px;
  line-height: 1.7;
}
</style>
