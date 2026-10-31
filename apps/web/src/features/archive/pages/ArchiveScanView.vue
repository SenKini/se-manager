<script setup lang="ts">
import { nextTick, ref } from 'vue'
import { useRouter } from 'vue-router'

import type { LoadFunction, TreeInstance } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { listArchiveSubdirs, scanScope } from '../api'
import { formatSize, saveBatch } from '../state'
import type { ArchiveBatchItem, ArchiveSubdir, ScanEntry } from '../types'

const router = useRouter()
const treeRef = ref<TreeInstance>()
const root = ref('')
const scope = ref('')
const entries = ref<ScanEntry[]>([])
const scanning = ref(false)
const error = ref('')

const treeProps = {
  label: 'name',
  isLeaf: (data: ArchiveSubdir) => !data.has_subdirs,
}

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function selectScope(path: string) {
  scope.value = path
  scanning.value = true
  error.value = ''
  entries.value = []
  try {
    const data = await scanScope(path)
    if (scope.value !== path) return
    entries.value = data.items
  } catch (cause) {
    if (scope.value !== path) return
    entries.value = []
    report(cause)
  } finally {
    if (scope.value === path) scanning.value = false
  }
}

const loadNode: LoadFunction = async (node, resolve, reject) => {
  try {
    const parent = node.level === 0 ? undefined : (node.data as ArchiveSubdir).path
    const data = await listArchiveSubdirs(parent)
    root.value = data.root
    resolve(data.items)
    if (node.level === 0 && !scope.value && data.items.length > 0) {
      const first = data.items[0]!
      await nextTick()
      treeRef.value?.setCurrentKey(first.path)
      await selectScope(first.path)
    }
  } catch (cause) {
    report(cause)
    reject()
  }
}

function onNodeClick(data: ArchiveSubdir) {
  void selectScope(data.path)
}

function rescan() {
  if (scope.value) void selectScope(scope.value)
}

function next() {
  if (entries.value.length === 0) return
  const items: ArchiveBatchItem[] = entries.value.map((entry) => ({
    key: 'scan-' + entry.path,
    path: entry.path,
    title: entry.name,
    display_path: entry.path,
    size_bytes: entry.size_bytes,
    modified_at: entry.modified_at,
    child_options: entry.children.map((child) => ({
      name: child.name,
      path: child.path,
      is_dir: child.is_dir,
      size_bytes: child.size_bytes,
    })),
    children: [],
  }))
  saveBatch({ source: 'scan', items })
  void router.push({ name: 'archive-review' })
}
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>归档 · 目录扫描</h1>
        <p class="sub">当前扫描范围 {{ scope || '未选择' }} · 扫描到 {{ entries.length }} 个条目</p>
      </div>
      <div class="acts">
        <el-button data-test="back-entry" @click="router.push({ name: 'archive' })">
          返回入口
        </el-button>
        <el-button
          type="primary"
          data-test="next-review"
          :disabled="scanning || entries.length === 0"
          @click="next"
        >
          下一步 · 确认一级清单
        </el-button>
      </div>
    </header>

    <el-steps class="steps" :active="1" simple>
      <el-step title="选择扫描范围" />
      <el-step title="确认一级清单" />
      <el-step title="逐条编辑并归档" />
    </el-steps>

    <section class="content">
      <el-alert
        v-if="error"
        class="error"
        :title="error"
        type="error"
        :closable="false"
        show-icon
      />
      <div class="workspace flush">
        <aside class="panel">
          <div class="panel-head">
            <h3>扫描范围</h3>
            <span class="count root-path">{{ root }}</span>
          </div>
          <el-scrollbar class="tree-scroll">
            <el-tree
              ref="treeRef"
              class="dir-tree"
              lazy
              node-key="path"
              highlight-current
              :props="treeProps"
              :load="loadNode"
              :expand-on-click-node="false"
              empty-text="归档主目录下还没有子目录"
              @node-click="onNodeClick"
            >
              <template #default="{ data }">
                <span class="tree-row">
                  <span class="tree-name">{{ data.name }}</span>
                  <span class="tree-note">{{ data.entry_count }} 条目</span>
                </span>
              </template>
            </el-tree>
          </el-scrollbar>
          <p class="panel-foot hint">点击目录作为扫描范围，展开箭头可继续下钻子目录</p>
        </aside>

        <div class="panel">
          <div class="panel-toolbar">
            <span class="dim">范围内每个条目会生成一条一级资源</span>
            <el-button :loading="scanning" @click="rescan">重新扫描</el-button>
          </div>
          <div class="panel-body">
            <el-table v-auto-fit-columns :data="entries" height="100%" row-key="path">
              <el-table-column label="名称" min-width="240">
                <template #default="{ row }"
                  ><span class="t1">{{ row.name }}</span></template
                >
              </el-table-column>
              <el-table-column label="形态" width="100">
                <template #default="{ row }">
                  <el-tag size="small" effect="plain">{{ row.is_dir ? '目录' : '文件' }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="大小" width="110">
                <template #default="{ row }">{{ formatSize(row.size_bytes) }}</template>
              </el-table-column>
              <el-table-column label="子条目" width="90">
                <template #default="{ row }">{{ row.children.length }}</template>
              </el-table-column>
              <el-table-column label="修改时间" width="170">
                <template #default="{ row }"
                  ><span class="dt">{{ row.modified_at }}</span></template
                >
              </el-table-column>
              <template #empty>这个范围里没有条目</template>
            </el-table>
          </div>
        </div>
      </div>
    </section>
  </AppShell>
</template>

<style scoped>
.steps {
  margin: 0 24px;
}

.content {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  padding: 14px 24px 18px;
}

.root-path {
  overflow: hidden;
  margin-left: auto;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tree-scroll {
  flex: 1;
  min-height: 0;
}

.dir-tree {
  padding: 4px 0;
  background: transparent;
}

.tree-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding-right: 10px;
}

.tree-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tree-note {
  flex: none;
  font-size: 11px;
  color: var(--mute-2);
}

:deep(.el-tree-node__content) {
  height: 34px;
  border-bottom: 1px solid var(--line-soft);
}

:deep(.el-tree-node__content:hover) {
  background: var(--surface-2);
}

:deep(.el-tree-node.is-current > .el-tree-node__content) {
  color: var(--ink);
  background: var(--brass-wash);
  box-shadow: inset 2px 0 0 var(--brass);
}

.panel-foot.hint {
  margin: 0;
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
