<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID } from '@/features/dictionary/types'
import type { DictNode } from '@/features/dictionary/types'

import { blankToNull } from '../form'
import type { FormOption } from '../form'
import { buildTypeOptions } from '../typeOptions'
import type { ChildItemDraft } from '../types'
import ExtraFieldSection from './ExtraFieldSection.vue'
import ResourceFields from './ResourceFields.vue'

const props = withDefaults(
  defineProps<{
    visible: boolean
    heading?: string
    parentTypeId: number | null
    typeId: number | null
    typeLabel?: string | null
    draft: ChildItemDraft | null
    authorOptions?: FormOption[]
    showAuthor?: boolean
  }>(),
  { authorOptions: () => [], showAuthor: false },
)

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [draft: ChildItemDraft]
}>()

const form = reactive({
  title: '',
  typeId: null as number | null,
  authorId: null as number | null,
  alias: '',
  correctionId: null as number | null,
  date: '',
  coverPath: '',
  remark: '',
})
const roots = ref<DictNode[]>([])
const corrections = ref<DictNode[]>([])
const extras = ref<Record<number, string>>({})
const error = ref('')

const typeOptions = computed(() =>
  buildTypeOptions({
    roots: roots.value,
    child: true,
    parentTypeId: props.parentTypeId,
    currentId: form.typeId,
    currentLabel: props.typeLabel ?? null,
  }),
)

async function loadOptions() {
  try {
    const [tree, correctionList] = await Promise.all([
      fetchTree(),
      listOptions(RESOURCE_CORRECTION_ROOT_ID),
    ])
    roots.value = tree.roots
    corrections.value = correctionList
  } catch {
    roots.value = []
    corrections.value = []
  }
  if (!form.typeId) {
    const first = typeOptions.value[0]
    if (first) form.typeId = first.id
  }
}

watch(
  () => [props.visible, props.draft] as const,
  () => {
    if (!props.visible || !props.draft) return
    error.value = ''
    form.title = props.draft.title
    form.authorId = props.draft.author_id
    form.alias = props.draft.alias ?? ''
    form.correctionId = props.draft.correction_id ?? null
    form.date = props.draft.date ?? ''
    form.coverPath = props.draft.cover_path ?? ''
    form.remark = props.draft.remark ?? ''
    extras.value = { ...props.draft.extras }
    form.typeId = props.draft.type_id ?? props.typeId ?? props.parentTypeId
    void loadOptions()
  },
  { immediate: true },
)

function onTypeChange() {
  // 换成三级类型后，上一类型专属的扩展值已不适用
  extras.value = {}
}

function submit() {
  if (form.title.trim().length === 0) {
    error.value = '标题不能为空'
    return
  }
  emit('save', {
    title: form.title.trim(),
    alias: blankToNull(form.alias),
    type_id: form.typeId,
    author_id: form.authorId,
    correction_id: form.correctionId,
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
      二级条目的类型只能选上级类型下的二级类型；上级类型还没有二级类型时沿用上级类型。{{
        showAuthor ? '作者不选则继承上级资源。' : '作者继承上级资源。'
      }}
    </p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="submit">
      <ResourceFields
        v-model:title="form.title"
        v-model:type-id="form.typeId"
        v-model:author-id="form.authorId"
        v-model:alias="form.alias"
        v-model:date="form.date"
        v-model:cover-path="form.coverPath"
        v-model:correction-id="form.correctionId"
        v-model:remark="form.remark"
        :type-options="typeOptions"
        :author-options="authorOptions"
        :correction-options="corrections"
        :show-author="showAuthor"
        :show-file-path="false"
        :remark-rows="2"
        @type-change="onTypeChange"
        @error="error = $event"
      />
      <ExtraFieldSection v-model="extras" :type-id="form.typeId" />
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
