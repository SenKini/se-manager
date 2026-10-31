<script setup lang="ts">
import { computed } from 'vue'

import type { DictNode } from '@/features/dictionary/types'

/** 资源分类 tab：第一项固定是「全部」（不筛类型、只展示公有列）。 */
defineProps<{ categories: DictNode[] }>()

const typeId = defineModel<number | null>('typeId', { required: true })

const ALL = 'all'

const active = computed({
  get: () => (typeId.value === null ? ALL : String(typeId.value)),
  set: (name: string | number) => {
    typeId.value = name === ALL ? null : Number(name)
  },
})
</script>

<template>
  <section class="type-tabs">
    <el-tabs v-model="active" data-test="type-tabs">
      <el-tab-pane label="全部" :name="ALL" />
      <el-tab-pane
        v-for="item in categories"
        :key="item.id"
        :label="item.label"
        :name="String(item.id)"
      />
    </el-tabs>
  </section>
</template>

<style scoped>
.type-tabs {
  display: flex;
  flex: none;
  align-items: center;
  height: 46px;
  padding: 0 24px;
  background: var(--surface);
  border-bottom: 1px solid var(--line);
}

/* tab 只用来切分类，内容仍由下面的表格渲染，留个空内容区会把高度撑开 */
.type-tabs :deep(.el-tabs__header) {
  margin: 0;
}

.type-tabs :deep(.el-tabs__content) {
  display: none;
}
</style>
