<script setup lang="ts">
import type { DictNode } from '../types'

defineProps<{ roots: DictNode[]; selectedId: number | null }>()
const emit = defineEmits<{ select: [node: DictNode] }>()
</script>

<template>
  <div class="tree">
    <template v-for="root in roots" :key="root.id">
      <button class="tn l1" :class="{ on: selectedId === root.id }" @click="emit('select', root)">
        <span class="label">{{ root.label }}</span>
        <span class="num">{{ root.children.length }}</span>
      </button>
      <button
        v-for="child in root.children"
        :key="child.id"
        class="tn l2"
        :class="{ on: selectedId === child.id }"
        @click="emit('select', child)"
      >
        <span class="label">{{ child.label }}</span>
        <span class="num">{{ child.children.length }}</span>
      </button>
    </template>
  </div>
</template>

<style scoped>
.tree {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 7px 6px;
}
.tn {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  height: 32px;
  padding: 0 8px;
  border: 0;
  border-radius: 3px;
  background: transparent;
  font-size: 12px;
  color: var(--ink-2);
  text-align: left;
  cursor: pointer;
}
.tn.l2 {
  height: 30px;
  padding-left: 26px;
  font-size: 11.5px;
}
.tn:hover {
  background: var(--surface-2);
}
.tn.on {
  background: var(--brass-wash);
  color: var(--brass);
  font-weight: 500;
  box-shadow: inset 2px 0 0 var(--brass);
}
.label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.num {
  font-family: var(--mono);
  font-size: 10.5px;
  color: var(--mute-2);
}
.tn.on .num {
  color: var(--brass);
}
</style>
