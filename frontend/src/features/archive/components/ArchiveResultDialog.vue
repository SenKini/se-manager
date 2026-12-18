<script setup lang="ts">
import type { ArchiveResult } from '../types'

defineProps<{
  visible: boolean
  result: ArchiveResult | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  done: []
  close: []
}>()

function close() {
  emit('update:visible', false)
  emit('close')
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="归档结果"
    width="560px"
    @update:model-value="emit('update:visible', $event)"
  >
    <template v-if="result">
      <p class="summary">
        成功 {{ result.succeeded }} 条，失败 {{ result.failed }} 条
        <span v-if="result.mode === 'replace'" class="replaced">
          （覆盖模式：先删除原有 {{ result.replaced ?? 0 }} 条资源）
        </span>
      </p>
      <p v-if="result.backup" class="backup" data-test="archive-backup">
        已自动备份数据库：<span class="path">{{ result.backup }}</span>
      </p>
      <ul class="list">
        <li v-for="item in result.items" :key="item.resource_id">
          {{ item.code }} · {{ item.title }}
          <span v-if="item.children.length > 0">（二级 {{ item.children.length }} 条）</span>
        </li>
      </ul>
      <ul v-if="result.errors.length > 0" class="list errors">
        <li v-for="item in result.errors" :key="item.index">{{ item.title }}：{{ item.reason }}</li>
      </ul>
    </template>
    <template #footer>
      <el-button @click="close">关闭</el-button>
      <el-button type="primary" @click="emit('done')">查看资源列表</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.summary {
  margin: 0 0 10px;
  font-size: 13px;
}

.replaced {
  font-size: 12px;
  color: var(--mute);
}

.backup {
  margin: 0 0 10px;
  font-size: 12px;
  color: var(--mute);
}

.path {
  font-family: var(--font-mono);
  color: var(--ink-2);
  word-break: break-all;
}

.list {
  padding-left: 18px;
  margin: 0 0 10px;
  font-size: 12.5px;
  line-height: 1.8;
  color: var(--ink-2);
}

.errors {
  color: var(--clay);
}
</style>
