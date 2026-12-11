<script setup lang="ts">
import { computed } from 'vue'

interface ReportStat {
  label: string
  value: number
  bad?: boolean
}

const props = defineProps<{
  stats: ReportStat[]
  errors: { row: number; message: string }[]
  warnings?: { row: number; message: string }[]
  warningTotal?: number
  errorTitle: string
  successTitle: string
  warningTitle: string
}>()

const warningCount = computed(() => props.warningTotal ?? props.warnings?.length ?? 0)
const shownWarnings = computed(() => props.warnings ?? [])
</script>

<template>
  <div class="panel">
    <div class="stats">
      <div v-for="stat in stats" :key="stat.label" class="stat">
        <span class="sk">{{ stat.label }}</span>
        <b class="sv" :class="{ bad: stat.bad }">{{ stat.value }}</b>
      </div>
    </div>

    <el-alert
      v-if="errors.length > 0"
      :title="errorTitle"
      type="error"
      :closable="false"
      show-icon
    />
    <el-alert
      v-if="warningCount > 0"
      :title="warningTitle"
      type="warning"
      :closable="false"
      show-icon
    />
    <el-alert
      v-if="errors.length === 0 && warningCount === 0"
      :title="successTitle"
      type="success"
      :closable="false"
      show-icon
    />

    <el-table v-if="errors.length > 0" :data="errors" class="issues" max-height="240">
      <el-table-column label="行号" width="96">
        <template #default="{ row }">第 {{ row.row }} 行</template>
      </el-table-column>
      <el-table-column label="无法导入的原因" prop="message" />
    </el-table>

    <el-table
      v-if="warningCount > 0 && shownWarnings.length > 0"
      :data="shownWarnings"
      class="issues"
      max-height="240"
    >
      <el-table-column label="行号" width="96">
        <template #default="{ row }">第 {{ row.row }} 行</template>
      </el-table-column>
      <el-table-column label="提醒" prop="message" />
    </el-table>
    <p v-if="warningCount > shownWarnings.length" class="more">
      仅显示前 {{ shownWarnings.length }} 条提醒，共 {{ warningCount }} 条；其余请在工作中自查表格格式。
    </p>
  </div>
</template>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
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

.issues {
  margin-top: 2px;
}

.more {
  margin: 0;
  font-size: 11.5px;
  color: var(--mute);
}
</style>
