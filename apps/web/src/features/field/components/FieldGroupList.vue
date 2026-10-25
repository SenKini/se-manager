<script setup lang="ts">
import type { FieldGroup } from '../types'

defineProps<{ groups: FieldGroup[]; selectedId: number | null }>()
const emit = defineEmits<{ select: [group: FieldGroup] }>()
</script>

<template>
  <section class="panel">
    <div class="panel-h">
      <h3>资源类型</h3>
      <span class="cnt">{{ groups.length }}</span>
    </div>
    <div class="group-list">
      <button
        v-for="group in groups"
        :key="group.id"
        type="button"
        class="group"
        :class="{ active: group.id === selectedId }"
        @click="emit('select', group)"
      >
        <span class="label">
          {{ group.label }}
          <small v-if="group.parent_id !== 2">二级</small>
        </span>
        <span class="mono">{{ group.field_count }}</span>
      </button>
    </div>
    <footer class="panel-f">
      <span class="hint">字段只能挂在一级/二级资源类型上，key 在同一类型内唯一。</span>
    </footer>
  </section>
</template>

<style scoped>
.panel {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}
.panel-h {
  height: 46px;
  flex: none;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 0 16px;
  border-bottom: 1px solid var(--line-soft);
}
.panel-h h3 {
  margin: 0;
  font-family: var(--serif);
  font-size: 13.5px;
  font-weight: 600;
  letter-spacing: 0.03em;
  color: var(--ink);
}
.panel-h .cnt {
  font-family: var(--mono);
  font-size: 10.5px;
  color: var(--mute-2);
}
.group-list {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 6px 0;
}
.group {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 16px;
  border: 0;
  background: transparent;
  font: inherit;
  font-size: 12.5px;
  color: var(--ink-2);
  cursor: pointer;
  text-align: left;
}
.group:hover {
  background: var(--surface-2);
}
.group.active {
  background: var(--brass-wash);
  color: var(--ink);
  box-shadow: inset 2px 0 0 var(--brass);
}
.group small {
  margin-left: 6px;
  font-size: 10px;
  color: var(--mute-2);
}
.panel-f {
  height: 46px;
  flex: none;
  display: flex;
  align-items: center;
  padding: 0 16px;
  border-top: 1px solid var(--line-soft);
  background: var(--surface-2);
}
.mono {
  font-family: var(--mono);
  font-size: 11.5px;
  color: var(--ink-2);
}
.hint {
  font-size: 11px;
  color: var(--mute-2);
}
</style>
