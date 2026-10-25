<script setup lang="ts">
import { ref, watch } from 'vue'

import { listFieldDefinitions } from '../api'
import type { FieldDefinition } from '../types'

const props = defineProps<{ typeId: number | null }>()
const fields = ref<FieldDefinition[]>([])

watch(
  () => props.typeId,
  async (typeId) => {
    if (typeId === null) {
      fields.value = []
      return
    }
    try {
      fields.value = await listFieldDefinitions(typeId)
    } catch {
      fields.value = []
    }
  },
  { immediate: true },
)
</script>

<template>
  <section v-if="fields.length" class="extra">
    <h2>扩展字段</h2>
    <p class="hint">按所选类型的字段定义渲染，M1 只展示字段骨架，取值读写在 M2 接入。</p>
    <div class="grid2">
      <label v-for="field in fields" :key="field.id" class="field">
        <span class="lab">{{ field.label }}</span>
        <input class="inp" disabled placeholder="待接入" />
      </label>
    </div>
  </section>
</template>

<style scoped>
.extra {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding-top: 6px;
  border-top: 1px dashed var(--line);
}

.extra h2 {
  font-size: 14px;
}

.hint {
  margin: 0;
  font-size: 11.5px;
  color: var(--mute);
}
</style>
