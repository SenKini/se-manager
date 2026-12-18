<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

import ExtraFieldSection from '@/features/resource/components/ExtraFieldSection.vue'
import ResourceFields from '@/features/resource/components/ResourceFields.vue'
import { extrasToInput } from '@/features/resource/form'

import ArchiveChildTable from './ArchiveChildTable.vue'
import type { DictNode } from '@/features/dictionary/types'
import { typeHasChildren } from '@/features/resource/typeOptions'
import type { ArchiveBatchItem, ArchiveChildInput, DictOption } from '../types'

const props = defineProps<{
  visible: boolean
  item: ArchiveBatchItem | null
  typeTree: DictNode[]
  typeOptions: DictOption[]
  authorOptions: DictOption[]
  correctionOptions: DictOption[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [item: ArchiveBatchItem]
}>()

const form = reactive({
  title: '',
  typeId: null as number | null,
  alias: '',
  authorId: null as number | null,
  date: '',
  coverPath: '',
  correctionId: null as number | null,
  remark: '',
})
const extras = ref<Record<number, string>>({})
const picked = ref<string[]>([])
const childData = ref<Record<string, ArchiveChildInput>>({})

/** 二级勾选区跟当前表单类型走：改成有下级类型后立即出现，无需保存重开。 */
const showChildren = computed(
  () =>
    props.item !== null &&
    props.item.child_options.length > 0 &&
    (typeHasChildren(props.typeTree, form.typeId) ||
      picked.value.length > 0 ||
      (props.item.children?.length ?? 0) > 0),
)

function fillFields(current: ArchiveBatchItem) {
  form.title = current.title ?? ''
  form.typeId = current.type_id ?? null
  form.alias = current.alias ?? ''
  form.authorId = current.author_id ?? null
  form.date = current.date ?? ''
  form.coverPath = current.cover_path ?? ''
  form.correctionId = current.correction_id ?? null
  form.remark = current.remark ?? ''
  extras.value = Object.fromEntries(
    (current.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
  )
}

function fillChildren(current: ArchiveBatchItem) {
  const existing = current.children ?? []
  picked.value = existing.map((child) => child.name)
  const data: Record<string, ArchiveChildInput> = {}
  for (const option of current.child_options) {
    data[option.name] = { name: option.name, title: option.title }
  }
  for (const child of existing) data[child.name] = { ...data[child.name], ...child }
  childData.value = data
}

function fill(current: ArchiveBatchItem) {
  fillFields(current)
  fillChildren(current)
}

watch(
  () => [props.visible, props.item] as const,
  () => {
    if (props.visible && props.item) fill(props.item)
  },
  { immediate: true },
)

function close() {
  emit('update:visible', false)
}

function onTypeChange() {
  extras.value = {}
}

function childTitle(name: string): string {
  return childData.value[name]?.title?.trim() || name
}

function save() {
  if (!props.item || !form.title.trim()) return
  const children: ArchiveChildInput[] = picked.value.map((name) => ({
    ...childData.value[name],
    name,
    title: childTitle(name),
  }))
  emit('save', {
    ...props.item,
    title: form.title.trim(),
    alias: form.alias,
    type_id: form.typeId,
    author_id: form.authorId,
    correction_id: form.correctionId,
    date: form.date,
    remark: form.remark.trim() || null,
    cover_path: form.coverPath.trim() || null,
    extras: extrasToInput(extras.value),
    children,
  })
  close()
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="编辑归档条目"
    width="920px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="hint">
      归档就是一次预填写的资源新增：这里填写的内容会原样写进新资源，编号由系统按类型分配。
    </p>
    <el-form label-position="top" @submit.prevent="save">
      <ResourceFields
        v-model:title="form.title"
        v-model:type-id="form.typeId"
        v-model:alias="form.alias"
        v-model:author-id="form.authorId"
        v-model:date="form.date"
        v-model:cover-path="form.coverPath"
        v-model:correction-id="form.correctionId"
        v-model:remark="form.remark"
        :type-options="typeOptions"
        :author-options="authorOptions"
        :correction-options="correctionOptions"
        :show-file-path="false"
        :remark-rows="2"
        @type-change="onTypeChange"
      />

      <el-form-item v-if="item" label="来源路径">
        <el-input :model-value="item.display_path" readonly />
      </el-form-item>

      <ExtraFieldSection v-model="extras" :type-id="form.typeId" />

      <template v-if="showChildren">
        <div class="child-head">
          二级条目
          <span class="dim">
            勾选后作为该资源的二级条目；标题、类型与作者在「确认清单」里逐条编辑
          </span>
        </div>
        <ArchiveChildTable v-model="picked" :options="item.child_options" />
      </template>

      <div class="foot">
        <el-button @click="close">取消</el-button>
        <el-button
          type="primary"
          data-test="item-save"
          :disabled="!form.title.trim()"
          @click="save"
        >
          保存条目
        </el-button>
      </div>
    </el-form>
  </el-dialog>
</template>

<style scoped>
.hint {
  margin: -4px 0 12px;
  font-size: 12px;
  line-height: 1.7;
  color: var(--mute);
}

.child-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin: 14px 0 8px;
  font-size: 13px;
  color: var(--ink-2);
}

.foot {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 16px;
}
</style>
