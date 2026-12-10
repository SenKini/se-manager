<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { createBackup, listBackups } from '../api'
import type { BackupFile } from '../types'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

const items = ref<BackupFile[]>([])
const dir = ref('')
const loading = ref(false)
const running = ref(false)
const error = ref('')

function report(cause: unknown) {
  error.value = cause instanceof Error ? cause.message : String(cause)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await listBackups()
    items.value = data.items
    dir.value = data.dir
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
}

async function backup() {
  running.value = true
  error.value = ''
  try {
    const file = await createBackup()
    ElMessage.success('已备份到 ' + file.name)
    await load()
  } catch (cause) {
    report(cause)
  } finally {
    running.value = false
  }
}

watch(
  () => props.visible,
  (visible) => {
    if (visible) void load()
  },
)
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="数据库备份"
    width="720px"
    @update:model-value="emit('update:visible', $event)"
  >
    <div class="head">
      <p class="hint">
        备份使用 SQLite 的 VACUUM INTO
        生成一致性快照；优先写入「备份」主目录，未配置时写到数据库同目录的 backups/
        下。备份文件不会自动清理。
      </p>
      <el-button type="primary" :loading="running" data-test="create-backup" @click="backup">
        立即备份
      </el-button>
    </div>

    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <p class="dir">{{ dir || '备份目录：未读取' }}</p>

    <el-table v-auto-fit-columns v-loading="loading" :data="items" max-height="360" row-key="path">
      <el-table-column label="文件名" min-width="240">
        <template #default="{ row }"
          ><span class="mono">{{ row.name }}</span></template
        >
      </el-table-column>
      <el-table-column label="大小" width="100" prop="size_label" />
      <el-table-column label="生成时间" width="180">
        <template #default="{ row }"
          ><span class="dt">{{ row.created_at }}</span></template
        >
      </el-table-column>
      <template #empty>还没有备份，点「立即备份」生成第一份。</template>
    </el-table>

    <template #footer>
      <el-button @click="emit('update:visible', false)">关闭</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.head {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 10px;
}

.hint {
  flex: 1;
  margin: 0;
  font-size: 12px;
  line-height: 1.7;
  color: var(--mute);
}

.dir {
  margin: 8px 0;
  font-size: 11.5px;
  color: var(--mute-2);
  word-break: break-all;
}

.mono {
  font-family: var(--font-mono);
  font-size: 12px;
}
</style>
