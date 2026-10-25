<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import AppShell from '@/components/AppShell.vue'
import { listArchiveSubdirs, scanScope } from '../api'
import { formatSize, saveBatch } from '../state'
import type { ArchiveBatchItem, ArchiveSubdir, ScanEntry } from '../types'

const router = useRouter()
const root = ref('')
const subdirs = ref<ArchiveSubdir[]>([])
const scope = ref('')
const entries = ref<ScanEntry[]>([])
const loading = ref(false)
const error = ref('')

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function loadSubdirs() {
  loading.value = true
  error.value = ''
  try {
    const data = await listArchiveSubdirs()
    root.value = data.root
    subdirs.value = data.items
    if (!scope.value && data.items.length > 0) {
      await selectScope(data.items[0]!.path)
    }
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
}

async function selectScope(path: string) {
  scope.value = path
  try {
    const data = await scanScope(path)
    entries.value = data.items
  } catch (cause) {
    entries.value = []
    report(cause)
  }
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

onMounted(loadSubdirs)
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
          :disabled="entries.length === 0"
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
      <div class="split">
        <aside class="scope-list">
          <div class="scope-head">
            <span>扫描范围</span>
            <span class="dim">{{ root }}</span>
          </div>
          <el-scrollbar>
            <button
              v-for="item in subdirs"
              :key="item.path"
              type="button"
              class="scope-item"
              :class="{ active: item.path === scope }"
              @click="selectScope(item.path)"
            >
              <span class="scope-name">{{ item.name }}</span>
              <span class="dim">{{ item.entry_count }} 条目</span>
            </button>
            <p v-if="subdirs.length === 0" class="empty">归档主目录下还没有子目录</p>
          </el-scrollbar>
          <p class="hint">仅可选择子目录作为扫描范围</p>
        </aside>

        <div class="scope-body">
          <div class="scope-toolbar">
            <span class="dim">范围内每个条目会生成一条一级资源</span>
            <el-button :loading="loading" @click="rescan">重新扫描</el-button>
          </div>
          <div class="tablewrap">
            <el-table :data="entries" height="100%" row-key="path">
              <el-table-column label="名称" min-width="240" show-overflow-tooltip>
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
  flex: 1;
  min-height: 0;
  padding: 14px 24px 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.split {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: 14px;
}

.scope-list,
.scope-body {
  display: flex;
  flex-direction: column;
  min-height: 0;
  border: 1px solid var(--line-soft);
  background: var(--surface);
}

.scope-head {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 16px;
  font-size: 12.5px;
  border-bottom: 1px solid var(--line-soft);
}

.scope-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 10px 16px;
  font: inherit;
  font-size: 13px;
  color: var(--ink-2);
  text-align: left;
  cursor: pointer;
  background: none;
  border: 0;
  border-bottom: 1px solid var(--line-soft);
}

.scope-item.active {
  color: var(--ink);
  background: var(--brass-wash);
  box-shadow: inset 2px 0 0 var(--brass);
}

.scope-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.hint {
  padding: 10px 16px;
  margin: 0;
  font-size: 11.5px;
  color: var(--mute-2);
}

.empty {
  padding: 16px;
  margin: 0;
  font-size: 12.5px;
  color: var(--mute-2);
}

.scope-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 16px;
  border-bottom: 1px solid var(--line-soft);
}

.tablewrap {
  flex: 1;
  min-height: 0;
}

.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
