<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

import { fetchTree } from '@/features/dictionary/api'
import type { DictNode } from '@/features/dictionary/types'

import { buildTypeOptions } from '../typeOptions'
import type { ChildItemDraft } from '../types'
import ExtraFieldSection from './ExtraFieldSection.vue'
import ResourceCoverField from './ResourceCoverField.vue'

const props = defineProps<{
  visible: boolean
  heading?: string
  parentTypeId: number | null
  typeId: number | null
  typeLabel?: string | null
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
const roots = ref<DictNode[]>([])
const selectedTypeId = ref<number | null>(null)
const extras = ref<Record<number, string>>({})
const error = ref('')

const typeOptions = computed(() =>
  buildTypeOptions({
    roots: roots.value,
    child: true,
    parentTypeId: props.parentTypeId,
    currentId: selectedTypeId.value,
    currentLabel: props.typeLabel ?? null,
  }),
)

async function loadTypes() {
  try {
    const tree = await fetchTree()
    roots.value = tree.roots
  } catch {
    roots.value = []
  }
  if (!props.draft?.type_id) {
    const first = typeOptions.value[0]
    if (first) selectedTypeId.value = first.id
  }
}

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
    selectedTypeId.value = props.draft.type_id ?? props.typeId ?? props.parentTypeId
    void loadTypes()
  },
  { immediate: true },
)

function onTypeChange() {
  // 换成三级类型后，上一类型专属的扩展值已不适用
  extras.value = {}
}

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
    type_id: selectedTypeId.value,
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
      二级条目的类型只能选上级类型下的二级类型（如 动画 /
      剧集）；上级类型还没有二级类型时沿用上级类型。 作者继承上级资源。
    </p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item label="标题" required>
        <el-input data-test="child-title" v-model="form.title" placeholder="条目标题" clearable />
      </el-form-item>
      <el-form-item label="类型">
        <el-select
          v-model="selectedTypeId"
          data-test="child-type"
          filterable
          placeholder="选择类型"
          @change="onTypeChange"
        >
          <el-option
            v-for="option in typeOptions"
            :key="option.id"
            :label="option.label"
            :value="option.id"
          />
        </el-select>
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
      <ExtraFieldSection v-model="extras" :type-id="selectedTypeId" />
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
  line-height: 1.7;
}
</style>
