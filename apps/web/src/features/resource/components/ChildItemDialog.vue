<script setup lang="ts">
import { reactive, ref, watch } from 'vue'

import ExtraFieldSection from './ExtraFieldSection.vue'
import ResourceCoverField from './ResourceCoverField.vue'
import type { ChildItemDraft } from '../types'

const props = defineProps<{
  visible: boolean
  heading?: string
  typeId: number | null
  draft: ChildItemDraft | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [draft: ChildItemDraft]
}>()

const form = reactive({
  title: '',
  date: '',
  coverPath: '',
  remark: '',
})
const extras = ref<Record<number, string>>({})
const error = ref('')

watch(
  () => [props.visible, props.draft] as const,
  () => {
    if (!props.visible || !props.draft) return
    error.value = ''
    form.title = props.draft.title
    form.date = props.draft.date ?? ''
    form.coverPath = props.draft.cover_path ?? ''
    form.remark = props.draft.remark ?? ''
    extras.value = { ...props.draft.extras }
  },
  { immediate: true },
)

function blankToNull(value: string): string | null {
  const text = value.trim()
  return text ? text : null
}

function submit() {
  if (form.title.trim().length === 0) {
    error.value = '标题不能为空'
    return
  }
  emit('save', {
    title: form.title.trim(),
    date: blankToNull(form.date),
    cover_path: blankToNull(form.coverPath),
    remark: blankToNull(form.remark),
    extras: extras.value,
  })
  emit('update:visible', false)
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="heading ?? '编辑条目'"
    width="620px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="dialog-note">
      二级条目只需要填标题、日期、封面、备注与扩展字段，类型与作者继承上级资源。
    </p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item label="标题" required>
        <el-input data-test="child-title" v-model="form.title" placeholder="条目标题" clearable />
      </el-form-item>
      <el-form-item label="日期">
        <el-date-picker
          v-model="form.date"
          type="date"
          value-format="YYYY-MM-DD"
          placeholder="选择日期"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="封面路径">
        <ResourceCoverField
          v-model="form.coverPath"
          @clear-error="error = ''"
          @error="error = $event"
        />
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="补充说明" />
      </el-form-item>
      <ExtraFieldSection v-model="extras" :type-id="typeId" />
    </el-form>
    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button data-test="child-save" type="primary" @click="submit">保存条目</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.dialog-note {
  margin: 0 0 12px;
  color: var(--mute);
  font-size: 12px;
}
</style>
