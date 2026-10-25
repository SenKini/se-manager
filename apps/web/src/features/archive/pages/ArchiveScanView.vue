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
      <div class="workspace flush">
        <aside class="panel">
          <div class="panel-head">
            <h3>扫描范围</h3>
            <span class="count root-path">{{ root }}</span>
          </div>
          <el-scrollbar>
            <button
              v-for="item in subdirs"
              :key="item.path"
              type="button"
              class="side-item"
              :class="{ active: item.path === scope }"
              @click="selectScope(item.path)"
            >
              <span class="side-name">{{ item.name }}</span>
              <span class="side-note">{{ item.entry_count }} 条目</span>
            </button>
            <p v-if="subdirs.length === 0" class="empty">归档主目录下还没有子目录</p>
          </el-scrollbar>
          <p class="panel-foot hint">仅可选择子目录作为扫描范围</p>
        </aside>

        <div class="panel">
          <div class="panel-toolbar">
            <span class="dim">范围内每个条目会生成一条一级资源</span>
            <el-button :loading="loading" @click="rescan">重新扫描</el-button>
          </div>
          <div class="panel-body">
            <el-table :data="entries" height="100%" row-key="path">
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

.panel-foot.hint {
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
</style>
