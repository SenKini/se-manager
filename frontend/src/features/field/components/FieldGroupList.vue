<script setup lang="ts">
import { RESOURCE_TYPE_ROOT_ID } from '@/features/dictionary/types'

import type { FieldGroup } from '../types'

defineProps<{ groups: FieldGroup[]; selectedId: number | null }>()
const emit = defineEmits<{ select: [group: FieldGroup] }>()
</script>

<template>
  <section class="panel">
    <div class="panel-head">
      <h3>资源类型</h3>
      <span class="count">{{ groups.length }}</span>
    </div>
    <div class="group-list">
      <button
        v-for="group in groups"
        :key="group.id"
        type="button"
        class="side-item"
        :class="{ active: group.id === selectedId }"
        @click="emit('select', group)"
      >
        <span class="side-name">
          {{ group.label }}
          <small v-if="group.parent_id !== RESOURCE_TYPE_ROOT_ID">二级</small>
        </span>
        <span class="count">{{ group.field_count }}</span>
      </button>
    </div>
    <footer class="panel-foot">
      <span class="hint">字段只能挂在一级/二级资源类型上，key 在同一类型内唯一。</span>
    </footer>
  </section>
</template>

<style scoped>
.group-list {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 6px 0;
}

.side-item small {
  margin-left: 6px;
  font-size: 10px;
  color: var(--mute-2);
}
</style>
