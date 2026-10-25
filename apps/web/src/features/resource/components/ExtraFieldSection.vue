<script setup lang="ts">
import { ref, watch } from 'vue'

import { listFields } from '@/features/field/api'
import type { FieldDefinition } from '@/features/field/types'

import ExtraFieldInput from './ExtraFieldInput.vue'

const props = defineProps<{ typeId: number | null }>()
const values = defineModel<Record<number, string>>({ required: true })
const fields = ref<FieldDefinition[]>([])

watch(
  () => props.typeId,
  async (typeId) => {
    fields.value = typeId === null ? [] : await listFields(typeId)
  },
  { immediate: true },
)

function setValue(fieldId: number, value: string) {
  values.value = { ...values.value, [fieldId]: value }
}
</script>

<template>
  <section v-if="fields.length" class="extra">
    <h2>扩展字段</h2>
    <p class="hint">字段定义来自「字段」模块，按资源类型自动带出，保存时按字段类型校验。</p>
    <div class="form-grid">
      <el-form-item v-for="field in fields" :key="field.id" :label="field.label">
        <ExtraFieldInput
          :field="field"
          :model-value="values[field.id] ?? ''"
          @update:model-value="(value: string) => setValue(field.id, value)"
        />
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
