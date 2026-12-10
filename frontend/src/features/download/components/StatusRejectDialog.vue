<script setup lang="ts">
import type { RejectedItem } from '../types'

defineProps<{
  visible: boolean
  rejected: RejectedItem[]
}>()

const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

function close() {
  emit('update:visible', false)
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="无法标记状态"
    width="640px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="lead">
      共
      {{ rejected.length }}
      项目前无法标记。批量标记为整批处理：只要批内存在无法处理的记录，整批都不会被修改。
    </p>
    <el-table v-auto-fit-columns :data="rejected" size="small" max-height="320">
      <el-table-column label="记录" min-width="240">
        <template #default="{ row }">{{ row.url || `#${row.id}` }}</template>
      </el-table-column>
      <el-table-column label="原因" min-width="260">
        <template #default="{ row }">{{ row.reason }}</template>
      </el-table-column>
    </el-table>
    <!-- 整批不生效，没有「重试」可直接重来：用户关窗后重新勾选再标一次即可（R-034）。 -->
    <template #footer>
      <el-button type="primary" data-test="reject-ok" @click="close">知道了</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.lead {
  margin: 0 0 12px;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--ink-2);
}
</style>
