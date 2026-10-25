<script setup lang="ts">
import type { ImportResult } from '../types'

const visible = defineModel<boolean>({ required: true })
defineProps<{ result: ImportResult | null }>()
const emit = defineEmits<{ (event: 'go'): void }>()
</script>

<template>
  <el-dialog v-model="visible" title="导入完成" width="520px">
    <div v-if="result" class="result">
      <div class="stats">
        <div class="stat">
          <span class="sk">新增</span><b class="sv">{{ result.created }}</b>
        </div>
        <div class="stat">
          <span class="sk">更新</span><b class="sv">{{ result.updated }}</b>
        </div>
        <div class="stat">
          <span class="sk">删除</span><b class="sv">{{ result.deleted }}</b>
        </div>
      </div>
      <p v-if="result.backup" class="dmeta">备份文件：{{ result.backup }}</p>
      <p class="hint">导入记录已写入日志，可到日志页查看。</p>
    </div>
    <template #footer>
      <el-button @click="visible = false">关闭</el-button>
      <el-button type="primary" @click="emit('go')">查看资源列表</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.result {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  background: var(--surface-2);
  border: 1px solid var(--line);
  border-radius: var(--radius-sm);
}

.stat {
  padding: 9px 14px;
  border-left: 1px solid var(--line-soft);
}

.stat:first-child {
  border-left: 0;
}

.sk {
  display: block;
  font-size: 10.5px;
  letter-spacing: 0.08em;
  color: var(--mute-2);
}

.sv {
  display: block;
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: 18px;
  font-weight: 500;
  color: var(--ink);
}

.dmeta {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--mute);
  word-break: break-all;
}

.hint {
  margin: 0;
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
