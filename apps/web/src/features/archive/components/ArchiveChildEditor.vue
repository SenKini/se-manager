<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import type { DictNode } from '@/features/dictionary/types'
import ChildItemDialog from '@/features/resource/components/ChildItemDialog.vue'
import { extrasToInput } from '@/features/resource/form'
import type { FormOption } from '@/features/resource/form'
import type { ChildItemDraft } from '@/features/resource/types'
import { defaultChildTypeId } from '@/features/resource/typeOptions'

import type { ArchiveBatchItem, ArchiveChildInput } from '../types'

const props = withDefaults(
  defineProps<{
    visible: boolean
    item: ArchiveBatchItem | null
    childName: string | null
    typeTree: DictNode[]
    authorOptions?: FormOption[]
  }>(),
  { authorOptions: () => [] },
)

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [item: ArchiveBatchItem]
}>()

const draft = ref<ChildItemDraft | null>(null)
const current = computed(() =>
  (props.item?.children ?? []).find((child) => child.name === props.childName),
)
const parentTypeId = computed(() => props.item?.type_id ?? null)

function toDraft(child: ArchiveChildInput): ChildItemDraft {
  return {
    title: child.title ?? child.name,
    alias: child.alias ?? null,
    type_id: child.type_id ?? defaultChildTypeId(props.typeTree, parentTypeId.value),
    author_id: child.author_id ?? null,
    correction_id: child.correction_id ?? null,
    date: child.date ?? null,
    cover_path: child.cover_path ?? null,
    remark: child.remark ?? null,
    extras: Object.fromEntries(
      (child.extras ?? []).map((extra) => [extra.field_id, extra.value ?? '']),
    ),
  }
}

watch(
  () => [props.visible, props.childName] as const,
  () => {
    const child = current.value
    if (props.visible && child) draft.value = toDraft(child)
  },
  { immediate: true },
)

function save(value: ChildItemDraft) {
  const item = props.item
  const name = props.childName
  if (!item || name === null) return
  const children = (item.children ?? []).map((child) =>
    child.name === name
      ? {
          ...child,
          title: value.title,
          alias: value.alias,
          type_id: value.type_id,
          author_id: value.author_id,
          correction_id: value.correction_id,
          date: value.date,
          cover_path: value.cover_path,
          remark: value.remark,
          extras: extrasToInput(value.extras),
        }
      : child,
  )
  emit('save', { ...item, children })
  emit('update:visible', false)
}
</script>

<template>
  <ChildItemDialog
    :visible="visible"
    heading="编辑二级条目"
    :parent-type-id="parentTypeId"
    :type-id="draft?.type_id ?? null"
    :draft="draft"
    :author-options="authorOptions"
    :show-author="true"
    @update:visible="emit('update:visible', $event)"
    @save="save"
  />
</template>
