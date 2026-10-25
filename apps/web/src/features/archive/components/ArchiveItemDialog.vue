<script setup lang="ts">
import { ref, watch } from 'vue'

import ChildItemDialog from '@/features/resource/components/ChildItemDialog.vue'
import ExtraFieldSection from '@/features/resource/components/ExtraFieldSection.vue'
import ResourceCoverField from '@/features/resource/components/ResourceCoverField.vue'
import type { ChildItemDraft } from '@/features/resource/types'
import type { ArchiveBatchItem, ArchiveChildInput, ArchiveExtraInput, DictOption } from '../types'

const props = defineProps<{
  visible: boolean
  item: ArchiveBatchItem | null
  typeOptions: DictOption[]
  authorOptions: DictOption[]
  correctionOptions: DictOption[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [item: ArchiveBatchItem]
}>()

const title = ref('')
const typeId = ref<number | null>(null)
const authorId = ref<number | null>(null)
const correctionId = ref<number | null>(null)
const date = ref<string | null>(null)
const remark = ref('')
const coverPath = ref('')
const extras = ref<Record<number, string>>({})
const picked = ref<string[]>([])
const childData = ref<Record<string, ArchiveChildInput>>({})
const childName = ref('')
const childVisible = ref(false)
const childDraft = ref<ChildItemDraft | null>(null)

function fill(current: ArchiveBatchItem) {
  title.value = current.title ?? ''
  typeId.value = current.type_id ?? null
  authorId.value = current.author_id ?? null
  correctionId.value = current.correction_id ?? null
  date.value = current.date ?? null
  remark.value = current.remark ?? ''
  coverPath.value = current.cover_path ?? ''
  extras.value = Object.fromEntries(
    (current.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
  )
  const existing = current.children ?? []
  picked.value = existing.map((child) => child.name)
  childData.value = Object.fromEntries(existing.map((child) => [child.name, child]))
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

function onSelectionChange(rows: { name: string }[]) {
  picked.value = rows.map((row) => row.name)
}

function draftOf(child: ArchiveChildInput): ChildItemDraft {
  return {
    title: child.title ?? child.name,
    type_id: child.type_id ?? null,
    date: child.date ?? null,
    cover_path: child.cover_path ?? null,
    remark: child.remark ?? null,
    extras: Object.fromEntries(
      (child.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
    ),
  }
}

function openChild(name: string) {
  childName.value = name
  childDraft.value = draftOf(childData.value[name] ?? { name })
  childVisible.value = true
}

function saveChild(draft: ChildItemDraft) {
  const name = childName.value
  if (!name) return
  const previous = childData.value[name]
  childData.value = {
    ...childData.value,
    [name]: {
      ...previous,
      name,
      title: draft.title,
      type_id: draft.type_id,
      date: draft.date,
      cover_path: draft.cover_path,
      remark: draft.remark,
      extras: Object.entries(draft.extras).map(([fieldId, value]) => ({
        field_id: Number(fieldId),
        value: value.trim() ? value.trim() : null,
      })),
    },
  }
}

function childTitle(name: string): string {
  return childData.value[name]?.title ?? name
}

function buildExtras(): ArchiveExtraInput[] {
  return Object.entries(extras.value).map(([fieldId, value]) => ({
    field_id: Number(fieldId),
    value: value.trim() ? value.trim() : null,
  }))
}

function save() {
  if (!props.item || !title.value.trim()) return
  const children: ArchiveChildInput[] = picked.value.map((name) => ({
    ...childData.value[name],
    name,
    title: childTitle(name),
  }))
  emit('save', {
    ...props.item,
    title: title.value.trim(),
    type_id: typeId.value,
    author_id: authorId.value,
    correction_id: correctionId.value,
    date: date.value,
    remark: remark.value.trim() || null,
    cover_path: coverPath.value.trim() || null,
    extras: buildExtras(),
    children,
  })
  close()
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="编辑归档条目"
    width="760px"
    @update:model-value="emit('update:visible', $event)"
  >
    <p class="hint">
      归档就是一次预填写的资源新增：这里填写的内容会原样写进新资源，编号由系统按类型分配。
    </p>
    <el-form label-position="top" @submit.prevent="save">
      <el-form-item label="标题" required>
        <el-input v-model="title" data-test="item-title" placeholder="资源标题" />
      </el-form-item>
      <div class="grid">
        <el-form-item label="类型">
          <el-select v-model="typeId" clearable placeholder="选择类型" filterable>
            <el-option
              v-for="option in typeOptions"
              :key="option.id"
              :label="option.label"
              :value="option.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="作者">
          <el-select v-model="authorId" clearable filterable placeholder="暂不指定">
            <el-option
              v-for="option in authorOptions"
              :key="option.id"
              :label="option.label"
              :value="option.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="修正情况">
          <el-select v-model="correctionId" clearable placeholder="不填">
            <el-option
              v-for="option in correctionOptions"
              :key="option.id"
              :label="option.label"
              :value="option.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="日期">
          <el-date-picker
            v-model="date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
            style="width: 100%"
          />
        </el-form-item>
      </div>
      <el-form-item label="封面路径">
        <ResourceCoverField v-model="coverPath" />
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="remark" type="textarea" :rows="2" placeholder="补充说明" />
      </el-form-item>

      <ExtraFieldSection v-model="extras" :type-id="typeId" />

      <template v-if="item && item.child_options.length > 0">
        <div class="child-head">
          二级条目
          <span class="dim">勾选后作为该资源的二级条目，用「编辑」填标题与扩展字段</span>
        </div>
        <el-table
          :data="item.child_options"
          max-height="240"
          row-key="path"
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="44" :selectable="() => true" />
          <el-table-column prop="name" label="名称" min-width="200" />
          <el-table-column label="形态" width="80">
            <template #default="{ row }">{{ row.is_dir ? '目录' : '文件' }}</template>
          </el-table-column>
          <el-table-column label="标题" min-width="200">
            <template #default="{ row }">{{ childTitle(row.name) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="90" fixed="right" align="right">
            <template #default="{ row }">
              <el-button
                link
                type="primary"
                :disabled="!picked.includes(row.name)"
                @click="openChild(row.name)"
              >
                编辑
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </template>

      <ChildItemDialog
        v-model:visible="childVisible"
        :heading="'编辑二级条目 · ' + childName"
        :parent-type-id="typeId"
        :type-id="childData[childName]?.type_id ?? null"
        :draft="childDraft"
        @save="saveChild"
      />

      <div class="foot">
        <el-button @click="close">取消</el-button>
        <el-button type="primary" data-test="item-save" :disabled="!title.trim()" @click="save">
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

.grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.child-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin: 14px 0 8px;
  font-size: 13px;
  color: var(--ink-2);
}

.dim {
  font-size: 11.5px;
  color: var(--mute-2);
}

.foot {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 16px;
}
</style>
