<script setup lang="ts">
import type { ImportReport } from '../types'

defineProps<{ report: ImportReport }>()
</script>

<template>
  <div class="panel">
    <div class="stats">
      <div class="stat">
        <span class="sk">总行数</span><b class="sv">{{ report.total }}</b>
      </div>
      <div class="stat">
        <span class="sk">可导入</span><b class="sv">{{ report.valid }}</b>
      </div>
      <div class="stat">
        <span class="sk">错误</span>
        <b class="sv" :class="{ bad: report.errors.length > 0 }">{{ report.errors.length }}</b>
      </div>
    </div>

    <el-alert
      v-if="report.errors.length > 0"
      :title="
        '预检未通过：存在 ' + report.errors.length + ' 行无法解析。修正后重新预检，整批不会写入。'
      "
      type="error"
      :closable="false"
      show-icon
    />
    <el-alert v-else title="预检通过，可以开始导入。" type="success" :closable="false" show-icon />

    <el-table v-auto-fit-columns v-if="report.errors.length > 0" :data="report.errors" class="errs">
      <el-table-column label="行号" width="110">
        <template #default="{ row }">第 {{ row.row }} 行</template>
      </el-table-column>
      <el-table-column label="无法导入的原因" prop="message" />
    </el-table>
  </div>
</template>

<style scoped>
.panel {
  padding: 4px 20px 16px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin: 12px 0;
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

.sv.bad {
  color: var(--clay);
}

.errs {
  margin-top: 12px;
}
</style>
