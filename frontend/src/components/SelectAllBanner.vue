<script setup lang="ts">
/** 列表全选条：四个列表共用，只做展示与转发，不碰接口（D-10 的分批提交在调用方）。 */
defineProps<{ selected: number; total: number; all: boolean; loading?: boolean }>()

const emit = defineEmits<{
  (event: 'select-all'): void
  (event: 'clear'): void
}>()
</script>

<template>
  <div class="selectall" data-test="select-all-banner">
    <span>已选 {{ selected }} 条，共 {{ total }} 条</span>
    <el-button v-if="all" link type="primary" data-test="clear-all" @click="emit('clear')">
      取消全选
    </el-button>
    <el-button
      v-else
      link
      type="primary"
      :loading="loading"
      :disabled="total === 0"
      data-test="select-all"
      @click="emit('select-all')"
    >
      选择全部 {{ total }} 条
    </el-button>
  </div>
</template>

<style scoped>
.selectall {
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 12.5px;
  color: var(--ink-2);
}
</style>
