<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'

import { createItem, updateItem } from '../api'
import { DICT_DEPTH_ITEM, type DictItemInput, type DictItemUpdate, type DictNode } from '../types'

const props = defineProps<{
  visible: boolean
  item: DictNode | null
  parentId: number
  parentLabel: string
  /** 父节点层级：在二级字典项（depth=2）下新增时，弹窗标题叫「新增三级字典项」。 */
  parentDepth?: number | null
}>()
const emit = defineEmits<{ 'update:visible': [value: boolean]; saved: [] }>()

const form = reactive({ key: '', value: '', label: '' })
const submitting = ref(false)
const error = ref('')

const editing = computed(() => props.item !== null)
const builtin = computed(() => props.item?.builtin === true)
const title = computed(() => {
  if (editing.value) return '编辑字典项'
  return props.parentDepth === DICT_DEPTH_ITEM ? '新增三级字典项' : '新增字典项'
})

watch(
  () => props.visible,
  (open) => {
    if (!open) return
    error.value = ''
    form.key = props.item?.key ?? ''
    form.value = props.item?.value ?? ''
    form.label = props.item?.label ?? ''
  },
)

function close() {
  emit('update:visible', false)
}

function createPayload(): DictItemInput {
  return {
    parent_id: props.parentId,
    key: form.key.trim() || null,
    value: form.value.trim() || null,
    label: form.label.trim(),
  }
}

function updatePayload(): DictItemUpdate {
  const label = form.label.trim()
  if (builtin.value) return { label }
  return {
    key: form.key.trim() || null,
    value: form.value.trim() || null,
    label,
  }
}

async function submit() {
  if (submitting.value) return
  error.value = ''
  if (!form.label.trim()) {
    error.value = '标签不能为空'
    return
  }
  submitting.value = true
  try {
    if (editing.value && props.item) {
      await updateItem(props.item.id, updatePayload())
    } else {
      await createItem(createPayload())
    }
    emit('saved')
    close()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="title"
    width="440px"
    @update:model-value="emit('update:visible', $event)"
  >
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item v-if="!editing" label="所属父级">
        <el-input :model-value="parentLabel" readonly />
      </el-form-item>
      <el-form-item label="key">
        <el-input
          v-model="form.key"
          data-test="dict-key"
          placeholder="同类型内唯一，可留空"
          :disabled="builtin"
        />
      </el-form-item>
      <el-form-item label="value">
        <el-input v-model="form.value" data-test="dict-value" :disabled="builtin" />
      </el-form-item>
      <el-form-item label="标签" required>
        <el-input v-model="form.label" data-test="dict-label" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>
