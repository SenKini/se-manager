<script setup lang="ts">
import { computed, ref, watch } from 'vue'

import type { DictNode } from '@/features/dictionary/types'
import ChildItemDialog from '@/features/resource/components/ChildItemDialog.vue'
import type { ChildItemDraft } from '@/features/resource/types'
import { defaultChildTypeId } from '@/features/resource/typeOptions'

import type { ArchiveBatchItem, ArchiveExtraInput } from '../types'

const props = defineProps<{
  visible: boolean
  item: ArchiveBatchItem | null
  childName: string | null
  typeTree: DictNode[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [item: ArchiveBatchItem]
}>()

const draft = ref<ChildItemDraft | null>(null)
const current = computed(() =>
  (props.item?.children ?? []).find((child) => child.name === props.childName),
)
const parentTypeId = computed(() => props.item?.type_id ?? null)

watch(
  () => [props.visible, props.childName] as const,
  () => {
    const child = current.value
    if (!props.visible || !child) return
    draft.value = {
      title: child.title ?? child.name,
      type_id: child.type_id ?? defaultChildTypeId(props.typeTree, parentTypeId.value),
      date: child.date ?? null,
      cover_path: child.cover_path ?? null,
      remark: child.remark ?? null,
      extras: Object.fromEntries(
        (child.extras ?? []).map((extra) => [extra.field_id, extra.value ?? '']),
      ),
    }
  },
  { immediate: true },
)

function toExtras(value: ChildItemDraft): ArchiveExtraInput[] {
  return Object.entries(value.extras).map(([fieldId, text]) => ({
    field_id: Number(fieldId),
    value: text.trim() ? text.trim() : null,
  }))
}

function save(value: ChildItemDraft) {
  const item = props.item
  const name = props.childName
  if (!item || name === null) return
  const children = (item.children ?? []).map((child) =>
    child.name === name
      ? {
          ...child,
          title: value.title,
          type_id: value.type_id,
          date: value.date,
          cover_path: value.cover_path,
          remark: value.remark,
          extras: toExtras(value),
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
    @update:visible="emit('update:visible', $event)"
    @save="save"
  />
</template>
