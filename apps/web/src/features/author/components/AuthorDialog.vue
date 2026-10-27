<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import DateField from '@/components/DateField.vue'
import { dateIssue } from '@/lib/date'
import { useFormError } from '@/lib/formErrors'
import { blankToNull } from '@/lib/text'

import { createAuthor, updateAuthor } from '../api'
import type { Author, AuthorInput } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const props = defineProps<{
  visible: boolean
  author: Author | null
  types: DictNode[]
  statuses: DictNode[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  saved: []
}>()

const form = reactive({
  name: '',
  favoriteStatusId: null as number | null,
  deadline: '',
  remark: '',
  typeIds: [] as number[],
})

const submitting = ref(false)
const { message: error, set: setError, clear: clearError } = useFormError()

const title = computed(() => (props.author ? `编辑作者「${props.author.name}」` : '新增作者'))
const canSubmit = computed(() => form.name.trim().length > 0 && !submitting.value)

const visible = computed({
  get: () => props.visible,
  set: (value: boolean) => emit('update:visible', value),
})

function pick<T>(source: Author | null, read: (author: Author) => T, fallback: T): T {
  return source === null ? fallback : read(source)
}

function initialState(source: Author | null) {
  return {
    name: pick(source, (author) => author.name, ''),
    favoriteStatusId: pick(source, (author) => author.favorite_status_id, null),
    // 空字段在库里是 NULL：这里必须落成 '' 才能进 el-input / date-picker，
    // 否则 blankToNull 会对 null 调 trim() 直接抛 TypeError（R-003）。
    deadline: pick(source, (author) => author.deadline ?? '', ''),
    remark: pick(source, (author) => author.remark ?? '', ''),
    typeIds: pick(source, (author) => author.types.map((item) => item.id), [] as number[]),
  }
}

function reset() {
  Object.assign(form, initialState(props.author))
  clearError()
}

/** 用户一改输入，上一条报错就该消失（R-022）。 */
watch(form, clearError, { deep: true })

watch(
  () => [props.visible, props.author] as const,
  () => {
    if (props.visible) reset()
  },
  { immediate: true },
)

function payload(): AuthorInput {
  return {
    name: form.name.trim(),
    favorite_status_id: form.favoriteStatusId,
    deadline: blankToNull(form.deadline),
    remark: blankToNull(form.remark),
    type_ids: [...form.typeIds],
  }
}

async function save() {
  if (!canSubmit.value) return
  clearError()
  // 库里存着的非法日期回显后不能原样提交，否则等于永远改不掉（R-018）。
  const issue = dateIssue(form.deadline)
  if (issue !== null) {
    setError(issue)
    return
  }
  submitting.value = true
  try {
    if (props.author) {
      await updateAuthor(props.author.id, payload())
    } else {
      await createAuthor(payload())
    }
    ElMessage.success('已保存')
    visible.value = false
    emit('saved')
  } catch (cause) {
    setError(cause)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <el-dialog v-model="visible" :title="title" width="640px">
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="save">
      <div class="form-grid">
        <el-form-item label="作者名称" required>
          <el-input v-model="form.name" data-test="author-name" placeholder="作者名称" clearable />
        </el-form-item>
        <el-form-item label="收藏状态">
          <el-select v-model="form.favoriteStatusId" placeholder="选择收藏状态" clearable>
            <el-option
              v-for="status in statuses"
              :key="status.id"
              :label="status.label"
              :value="status.id"
            />
          </el-select>
        </el-form-item>
        <DateField v-model="form.deadline" label="截至日期" placeholder="仅展示，不提醒" />
      </div>
      <el-form-item label="作者类型">
        <el-checkbox-group v-model="form.typeIds" class="type-chips">
          <el-checkbox-button v-for="type in types" :key="type.id" :value="type.id">
            {{ type.label }}
          </el-checkbox-button>
        </el-checkbox-group>
        <p class="hint">类型与资源类型取自同一份字典；同一作者同一类型只保存一条。</p>
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="form.remark" type="textarea" :rows="3" placeholder="补充说明" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button
        data-test="author-save"
        type="primary"
        :disabled="!canSubmit"
        :loading="submitting"
        @click="save"
      >
        保存
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.type-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.hint {
  margin: 6px 0 0;
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
