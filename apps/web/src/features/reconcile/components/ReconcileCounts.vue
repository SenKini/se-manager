<script setup lang="ts">
import { computed } from 'vue'

import { KIND_LABELS, KIND_ORDER } from '../types'
import type { ReconcileSummary } from '../types'

const props = defineProps<{ summary: ReconcileSummary }>()

const rows = computed(() =>
  KIND_ORDER.map((kind) => ({
    kind,
    label: KIND_LABELS[kind],
    count: props.summary.counts[kind] ?? 0,
  })),
)
</script>

<template>
  <el-card class="panel" shadow="never">
    <template #header>
      <div class="panel-head">
        <span>差异分类</span>
        <span class="dim">合计 {{ summary.total_diffs }} 项</span>
      </div>
    </template>
    <div class="stats">
      <div v-for="row in rows" :key="row.kind" class="stat">
        <span class="stat-label">{{ row.label }}</span>
        <b class="stat-value mono">{{ row.count }}</b>
      </div>
      <div class="stat total">
        <span class="stat-label">合计</span>
        <b class="stat-value mono">{{ summary.total_diffs }}</b>
      </div>
    </div>
    <p v-if="summary.error" class="dim">失败原因：{{ summary.error }}</p>
  </el-card>
</template>

<style scoped>
.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}

.panel {
  margin-bottom: 16px;
  background: var(--surface);
  border: 1px solid var(--line);
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: var(--font-serif);
  font-size: 14px;
}

.mono {
  font-family: var(--font-mono);
}

.stats {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 10px;
}

.stat {
  padding: 10px 12px;
  background: var(--app);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
}

.stat-label {
  display: block;
  font-size: 11.5px;
  color: var(--mute);
}

.stat-value {
  display: block;
  margin-top: 4px;
  font-size: 20px;
  color: var(--brass);
}

.total .stat-value {
  color: var(--ink);
}
</style>
