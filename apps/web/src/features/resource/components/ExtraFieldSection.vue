<script setup lang="ts">
import { ref, watch } from 'vue'

import { listFieldDefinitions } from '../api'
import type { FieldDefinition } from '../types'

const props = defineProps<{ typeId: number | null }>()
const fields = ref<FieldDefinition[]>([])

watch(
  () => props.typeId,
  async (typeId) => {
    fields.value = typeId === null ? [] : await listFieldDefinitions(typeId)
  },
  { immediate: true },
)
</script>

<template>
  <section v-if="fields.length" class="extra">
    <h2>扩展字段</h2>
    <p class="hint">字段定义来自「字段」模块，按资源类型自动带出。</p>
    <div class="form-grid">
      <el-form-item v-for="field in fields" :key="field.id" :label="field.label">
        <el-input disabled placeholder="待接入" />
      </el-form-item>
    </div>
  </section>
</template>

<style scoped>
.extra {
  margin-top: 6px;
  padding-top: 14px;
  border-top: 1px solid var(--line-soft);
}

.extra h2 {
  font-size: 14px;
}

.hint {
  margin: 4px 0 12px;
  font-size: 11.5px;
  color: var(--mute);
}
</style>
