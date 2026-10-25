<script setup lang="ts">
import { ref, watch } from 'vue'

import type { ArchiveBatchItem, ArchiveChildInput, DictOption } from '../types'

const props = defineProps<{
  visible: boolean
  item: ArchiveBatchItem | null
  typeOptions: DictOption[]
  authorOptions: DictOption[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  save: [item: ArchiveBatchItem]
}>()

const title = ref('')
const typeId = ref<number | null>(null)
const authorId = ref<number | null>(null)
const date = ref<string | null>(null)
const remark = ref('')
const picked = ref<string[]>([])
const titles = ref<Record<string, string>>({})

watch(
  () => [props.visible, props.item] as const,
  () => {
    if (!props.visible || !props.item) return
    const current = props.item
    title.value = current.title ?? ''
    typeId.value = current.type_id ?? null
    authorId.value = current.author_id ?? null
    date.value = current.date ?? null
    remark.value = current.remark ?? ''
    const existing = current.children ?? []
    picked.value = existing.map((child) => child.name)
    titles.value = Object.fromEntries(
      existing.map((child) => [child.name, child.title ?? child.name]),
    )
  },
  { immediate: true },
)

function close() {
  emit('update:visible', false)
}

function onSelectionChange(rows: { name: string }[]) {
  picked.value = rows.map((row) => row.name)
}

function save() {
  if (!props.item || !title.value.trim()) return
  const children: ArchiveChildInput[] = picked.value.map((name) => ({
    name,
    title: titles.value[name] ?? name,
  }))
  emit('save', {
    ...props.item,
    title: title.value.trim(),
    type_id: typeId.value,
    author_id: authorId.value,
    date: date.value,
    remark: remark.value.trim() || null,
    children,
  })
  close()
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    title="编辑归档条目"
    width="720px"
    @update:model-value="emit('update:visible', $event)"
  >
    <el-form label-position="top" @submit.prevent="save">
      <el-form-item label="标题" required>
        <el-input v-model="title" data-test="item-title" placeholder="资源标题" />
      </el-form-item>
      <div class="grid">
        <el-form-item label="类型">
          <el-select v-model="typeId" clearable placeholder="选择类型">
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
        <el-form-item label="日期">
          <el-date-picker
            v-model="date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
          />
        </el-form-item>
      </div>
      <el-form-item label="备注">
        <el-input v-model="remark" type="textarea" :rows="2" placeholder="补充说明" />
      </el-form-item>

      <template v-if="item && item.child_options.length > 0">
        <div class="child-head">
          二级条目
          <span class="dim">勾选后作为该资源的二级条目，可单独改标题</span>
        </div>
        <el-table
          :data="item.child_options"
          max-height="240"
          row-key="path"
          @selection-change="onSelectionChange"
        >
          <el-table-column type="selection" width="44" :selectable="() => true" />
          <el-table-column prop="name" label="名称" min-width="200" show-overflow-tooltip />
          <el-table-column label="形态" width="80">
            <template #default="{ row }">{{ row.is_dir ? '目录' : '文件' }}</template>
          </el-table-column>
          <el-table-column label="标题" min-width="200">
            <template #default="{ row }">
              <el-input
                v-model="titles[row.name]"
                size="small"
                :disabled="!picked.includes(row.name)"
              />
            </template>
          </el-table-column>
        </el-table>
      </template>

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
.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.child-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin: 4px 0 8px;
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
