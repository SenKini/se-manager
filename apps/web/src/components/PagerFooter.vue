<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    page: number
    pageSize: number
    total: number
    /** 覆盖默认的「第 X / Y 页 · 每页 N 条」文案 */
    label?: string
    /** 右侧补充说明（如导出范围提示） */
    note?: string
  }>(),
  { label: '', note: '' },
)

const emit = defineEmits<{ 'update:page': [value: number] }>()

const totalPages = computed(() => Math.max(1, Math.ceil(props.total / props.pageSize)))
const text = computed(
  () => props.label || `第 ${props.page} / ${totalPages.value} 页 · 每页 ${props.pageSize} 条`,
)
const current = computed({
  get: () => props.page,
  set: (value: number) => emit('update:page', value),
})
</script>

<template>
  <footer class="pager">
    <span class="count">{{ text }}</span>
    <span v-if="note" class="dim note">{{ note }}</span>
    <el-pagination
      v-model:current-page="current"
      class="pages"
      layout="prev, pager, next"
      :page-size="pageSize"
      :total="total"
      :pager-count="5"
      background
    />
  </footer>
</template>
