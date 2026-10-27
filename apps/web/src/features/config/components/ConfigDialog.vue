<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { pickDirectory } from '@/api/files'
import { useFormError } from '@/lib/formErrors'
import { createConfig, ensureDir, inspectDir, updateConfig } from '../api'
import type { ConfigInput, DirConfig, PathState } from '../types'
import type { DictNode } from '@/features/dictionary/types'

const props = defineProps<{
  visible: boolean
  config: DirConfig | null
  types: DictNode[]
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  saved: []
}>()

const form = reactive({
  path: '',
  typeId: null as number | null,
  isMain: false,
})

const state = ref<PathState | null>(null)
const checking = ref(false)
const submitting = ref(false)
const { message: error, set: setError, clear: clearError } = useFormError()

const title = computed(() => (props.config ? '编辑 目录配置' : '新增 目录配置'))
const canSubmit = computed(
  () =>
    form.path.trim().length > 0 &&
    form.typeId !== null &&
    state.value?.absolute === true &&
    state.value?.exists === true &&
    state.value?.writable === true &&
    !submitting.value,
)

const visible = computed({
  get: () => props.visible,
  set: (value: boolean) => emit('update:visible', value),
})

/** 「路径存在」那一行：文件要单独说清不是目录，不能只说「不存在」（R-011）。 */
const existsText = computed(() => {
  const current = state.value
  if (current === null) return ''
  if (current.exists) return '通过 · 目录已存在'
  return `未通过 · ${current.reason || '目录不存在'}`
})

/** 只有「确实不存在、且上级可写」才给创建入口；同名是文件的不能创建。 */
const canCreate = computed(() => {
  const current = state.value
  if (current === null) return false
  return !current.exists && !current.is_file && current.creatable
})

let timer: ReturnType<typeof setTimeout> | undefined

function reset() {
  const source = props.config
  form.path = source?.path ?? ''
  form.typeId = source?.type_id ?? null
  form.isMain = source?.is_main ?? false
  state.value = null
  clearError()
  if (props.visible) void check()
}

async function check() {
  const path = form.path.trim()
  if (!path) {
    state.value = null
    return
  }
  checking.value = true
  try {
    state.value = await inspectDir(path)
  } catch (cause) {
    setError(cause)
  } finally {
    checking.value = false
  }
}

watch(
  () => [props.visible, props.config] as const,
  () => {
    if (props.visible) reset()
  },
  { immediate: true },
)
watch(
  () => form.path,
  () => {
    clearTimeout(timer)
    timer = setTimeout(() => void check(), 300)
  },
)
/** 用户一改输入，上一条报错就该消失（R-022）。 */
watch(form, clearError, { deep: true })

async function browse() {
  try {
    const selected = await pickDirectory('选择目录')
    if (selected) form.path = selected
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : String(cause)
  }
}

async function createMissing() {
  checking.value = true
  clearError()
  try {
    state.value = await ensureDir(form.path.trim())
  } catch (cause) {
    setError(cause)
  } finally {
    checking.value = false
  }
}

async function save() {
  if (!canSubmit.value || form.typeId === null) return
  submitting.value = true
  clearError()
  const payload: ConfigInput = {
    path: form.path.trim(),
    type_id: form.typeId,
    is_main: form.isMain,
  }
  try {
    if (props.config) {
      await updateConfig(props.config.id, payload)
    } else {
      await createConfig(payload)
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
    <p class="lead">保存前会校验路径存在性与可写性。</p>
    <el-alert v-if="error" class="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="save">
      <el-form-item label="路径" required>
        <el-input v-model="form.path" data-test="config-path" placeholder="绝对路径">
          <template #append>
            <el-button data-test="browse" @click="browse">浏览</el-button>
          </template>
        </el-input>
      </el-form-item>

      <div v-if="state" class="checks">
        <div class="check">
          <span class="clab">绝对路径</span>
          <el-tag :type="state.absolute ? 'success' : 'danger'" size="small" effect="plain">
            {{ state.absolute ? '通过 · 非相对路径' : '未通过 · 必须是绝对路径' }}
          </el-tag>
        </div>
        <div class="check">
          <span class="clab">路径存在</span>
          <el-tag :type="state.exists ? 'success' : 'danger'" size="small" effect="plain">
            {{ existsText }}
          </el-tag>
        </div>
        <div class="check">
          <span class="clab">可写</span>
          <el-tag
            :type="state.writable ? 'success' : state.exists ? 'danger' : 'info'"
            size="small"
            effect="plain"
          >
            {{ state.writable ? '通过 · 可写' : state.exists ? '未通过 · 目录不可写' : '未校验' }}
          </el-tag>
        </div>
        <div v-if="canCreate" class="create-row">
          <span>该路径在磁盘上不存在。可点击右侧按钮在当前位置创建后继续保存。</span>
          <el-button size="small" :loading="checking" @click="createMissing">创建该目录</el-button>
        </div>
      </div>

      <div class="form-grid">
        <el-form-item label="目录类型" required>
          <el-select v-model="form.typeId" data-test="config-type" placeholder="选择目录类型">
            <el-option v-for="type in types" :key="type.id" :label="type.label" :value="type.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="主目录">
          <el-radio-group v-model="form.isMain">
            <el-radio :value="false">普通目录</el-radio>
            <el-radio :value="true">设为「主目录」</el-radio>
          </el-radio-group>
          <p class="hint">设置主目录会自动取消该类型原来的主目录。</p>
        </el-form-item>
      </div>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button
        data-test="config-save"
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
.lead {
  margin: 0 0 12px;
  font-size: 12px;
  color: var(--mute-2);
}

.checks {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 16px;
  padding: 12px;
  background: var(--surface-2);
  border: 1px solid var(--line-soft);
  border-radius: var(--radius-sm);
}

.check {
  display: flex;
  align-items: center;
  gap: 12px;
}

.clab {
  width: 64px;
  font-size: 12px;
  color: var(--mute-2);
}

.create-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--ink-2);
}

.hint {
  margin: 4px 0 0;
  font-size: 11.5px;
  color: var(--mute-2);
}
</style>
