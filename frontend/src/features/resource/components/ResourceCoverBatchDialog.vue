<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { BATCH_SIZE, runChunks } from '@/lib/chunk'

import { assignCovers } from '../api'
import type { CoverMode, CoverSkippedItem } from '../types'

const props = defineProps<{ visible: boolean; ids: number[] }>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  applied: []
}>()

const MODES: { value: CoverMode; title: string; description: string }[] = [
  {
    value: 'same_name',
    title: '同目录同名图',
    description: '文件取同目录同名的图片；目录取它旁边同名的图片。按文件名取第一张。',
  },
  {
    value: 'first_in_dir',
    title: '目录首图',
    description: '目录取目录内第一张图片；文件取所在目录的第一张图片。按文件名排序。',
  },
]

const mode = ref<CoverMode>('same_name')
const saving = ref(false)
const error = ref('')
const skipped = ref<CoverSkippedItem[]>([])
const assigned = ref(0)
const submitted = ref(false)

watch(
  () => props.visible,
  (visible) => {
    if (!visible) return
    mode.value = 'same_name'
    saving.value = false
    error.value = ''
    skipped.value = []
    assigned.value = 0
    submitted.value = false
  },
)

function close() {
  emit('update:visible', false)
}

function finish() {
  emit('applied')
  close()
}

async function submit() {
  if (saving.value) return
  saving.value = true
  error.value = ''
  try {
    const results = await runChunks(props.ids, BATCH_SIZE, (batch) =>
      assignCovers(batch, mode.value),
    )
    const result = {
      updated: results.flatMap((item) => item.updated),
      skipped: results.flatMap((item) => item.skipped),
    }
    assigned.value = result.updated.length
    skipped.value = result.skipped
    submitted.value = true
    if (result.skipped.length === 0) {
      ElMessage.success('已为 ' + result.updated.length + ' 条资源分配封面')
      finish()
      return
    }
    ElMessage.warning(
      '已分配 ' + result.updated.length + ' 条，' + result.skipped.length + ' 条未找到封面',
    )
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="批量分配封面"
    width="560px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="lead">已选 {{ ids.length }} 条资源，已有封面会被替换。</p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-radio-group v-model="mode" class="modes" :disabled="submitted">
      <el-radio v-for="item in MODES" :key="item.value" :value="item.value" class="mode">
        <span class="mode-title">{{ item.title }}</span>
        <span class="mode-desc">{{ item.description }}</span>
      </el-radio>
    </el-radio-group>
    <template v-if="submitted">
      <el-alert
        class="result"
        :title="'已分配 ' + assigned + ' 条，' + skipped.length + ' 条未找到封面'"
        type="warning"
        :closable="false"
        show-icon
      />
      <ul class="skipped">
        <li v-for="item in skipped" :key="item.id">
          {{ item.code || '#' + item.id }}：{{ item.reason }}
        </li>
      </ul>
    </template>
    <template #footer>
      <template v-if="submitted">
        <el-button type="primary" @click="finish">关闭</el-button>
      </template>
      <template v-else>
        <el-button @click="close">取消</el-button>
        <el-button type="primary" :loading="saving" data-test="cover-assign" @click="submit">
          开始分配
        </el-button>
      </template>
    </template>
  </el-dialog>
</template>

<style scoped>
.lead {
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--mute);
}

.error {
  margin-bottom: 12px;
}

.modes {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 10px;
}

.mode {
  display: flex;
  align-items: flex-start;
  height: auto;
  margin-right: 0;
  padding: 10px 12px;
  white-space: normal;
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.mode-title {
  display: block;
  margin-bottom: 3px;
  font-weight: 600;
  color: var(--ink);
}

.mode-desc {
  display: block;
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--mute);
}

.result {
  margin-top: 14px;
}

.skipped {
  max-height: 180px;
  margin: 8px 0 0;
  padding-left: 18px;
  overflow: auto;
  font-size: 12px;
  line-height: 1.7;
  color: var(--ink-2);
}
</style>
