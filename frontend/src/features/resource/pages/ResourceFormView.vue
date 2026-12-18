<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import { dateIssue } from '@/lib/date'
import { useFormError } from '@/lib/formErrors'

import { listAuthorOptions } from '@/features/author/api'
import { fetchTree, listOptions } from '@/features/dictionary/api'
import { RESOURCE_CORRECTION_ROOT_ID } from '@/features/dictionary/types'
import { createResource, getResource, updateResource } from '../api'
import ExtraFieldSection from '../components/ExtraFieldSection.vue'
import ResourceFields from '../components/ResourceFields.vue'
import { blankToNull, describeSaveError, extrasToInput, titleFromPickedPath } from '../form'
import { buildTypeOptions, defaultChildTypeId, typeLabelOf } from '../typeOptions'
import type { AuthorOption } from '@/features/author/types'
import type { DictNode } from '@/features/dictionary/types'
import type { Resource, ResourceInput } from '../types'

const route = useRoute()
const router = useRouter()

const form = reactive({
  title: '',
  typeId: null as number | null,
  authorId: null as number | null,
  correctionId: null as number | null,
  alias: '',
  date: '',
  coverPath: '',
  filePath: '',
  remark: '',
})

const parent = ref<Resource | null>(null)
const extras = ref<Record<number, string>>({})
const code = ref('')
const typeRoots = ref<DictNode[]>([])
const currentTypeLabel = ref('')
const corrections = ref<DictNode[]>([])
const authors = ref<AuthorOption[]>([])
const submitting = ref(false)
/** 上一次按路径自动填入的标题：用户手改过标题后就不再覆盖。 */
const autoTitle = ref('')
const { message: error, set: setError, clear: clearError } = useFormError()
/** 用户一改输入，上一条报错就该消失（R-022）。 */
watch(form, clearError, { deep: true })

const resourceId = computed(() => {
  const raw = route.params.id
  return typeof raw === 'string' && /^\d+$/.test(raw) ? Number(raw) : null
})
const isEdit = computed(() => resourceId.value !== null)
const canSubmit = computed(() => form.title.trim().length > 0 && !submitting.value)
const isChild = computed(() => parent.value !== null)
const heading = computed(() => {
  if (isEdit.value) return isChild.value ? '编辑二级资源' : '编辑资源'
  return isChild.value ? '新增二级资源' : '新增资源'
})
const parentId = computed(() => {
  const raw = route.query.parent_id
  return typeof raw === 'string' && /^\d+$/.test(raw) ? Number(raw) : null
})

const typeOptions = computed(() =>
  buildTypeOptions({
    roots: typeRoots.value,
    child: isChild.value,
    parentTypeId: parent.value?.type_id ?? null,
    currentId: form.typeId,
    currentLabel: currentTypeLabel.value,
  }),
)
const authorOptions = computed(() => authors.value.map((row) => ({ id: row.id, label: row.name })))
const typeHint = computed(() => (isChild.value ? '只能选上级类型下的二级类型' : ''))
const fileHint = computed(() => {
  if (isEdit.value) return ''
  return isChild.value
    ? '保存后移动到资源主目录并保留原文件名'
    : '保存后移动到资源主目录并按编号命名'
})

/** 二级资源只能选上级类型下的二级类型；上级类型还没有二级类型时才沿用上级类型。 */
function normalizeChildType() {
  const parentTypeId = parent.value?.type_id ?? null
  if (parentTypeId === null) return
  if (typeOptions.value.some((item) => item.id === form.typeId)) return
  form.typeId = defaultChildTypeId(typeRoots.value, parentTypeId)
  currentTypeLabel.value = typeLabelOf(typeRoots.value, form.typeId, '')
}

async function loadOptions() {
  const [tree, correctionList, authorList] = await Promise.all([
    fetchTree(),
    listOptions(RESOURCE_CORRECTION_ROOT_ID),
    listAuthorOptions(),
  ])
  typeRoots.value = tree.roots
  corrections.value = correctionList
  authors.value = authorList
}

async function loadExisting(id: number) {
  const data = await getResource(id)
  code.value = data.code
  form.title = data.title
  form.typeId = data.type_id
  currentTypeLabel.value = data.type_label ?? ''
  form.authorId = data.author_id
  form.correctionId = data.correction_id
  form.alias = data.alias ?? ''
  form.date = data.date ?? ''
  form.coverPath = data.cover_path ?? ''
  form.filePath = data.file_path ?? ''
  form.remark = data.remark ?? ''
  if (data.parent_id !== null) {
    parent.value = await getResource(data.parent_id)
    normalizeChildType()
  }
  extras.value = Object.fromEntries(
    (data.extras ?? []).map((item) => [item.field_id, item.value ?? '']),
  )
}

async function save() {
  if (!canSubmit.value) return
  clearError()
  // 历史脏数据（如 2025-13-45）回显后原样提交，等于把库里已有的错值继续保住，这里先挡一道。
  const issue = dateIssue(form.date)
  if (issue !== null) {
    setError(issue)
    return
  }
  submitting.value = true
  const payload: ResourceInput = {
    title: form.title.trim(),
    type_id: form.typeId,
    author_id: form.authorId,
    correction_id: form.correctionId,
    alias: blankToNull(form.alias),
    date: blankToNull(form.date),
    cover_path: blankToNull(form.coverPath),
    file_path: blankToNull(form.filePath),
    remark: blankToNull(form.remark),
    extras: extrasToInput(extras.value),
    parent_id: isEdit.value ? undefined : (parent.value?.id ?? null),
  }
  try {
    if (resourceId.value === null) {
      await createResource(payload)
    } else {
      await updateResource(resourceId.value, payload)
    }
    ElMessage.success('已保存')
    leave()
  } catch (cause) {
    setError(describeSaveError(cause))
  } finally {
    submitting.value = false
  }
}

function onTypeChange() {
  extras.value = {}
}

function onFilePicked(path: string, kind: 'file' | 'dir') {
  if (isEdit.value) return
  const next = titleFromPickedPath(path, kind)
  if (!next) return
  if (form.title.trim() === '' || form.title === autoTitle.value) {
    form.title = next
    autoTitle.value = next
  }
}

/** 二级资源无论新增还是编辑都回到它所属的二级资源列表；用 replace 免得 back 又退回编辑页。 */
function leave() {
  const id = parent.value?.id
  if (id !== undefined) {
    void router.replace({ name: 'resource-children', params: { id: String(id) } })
    return
  }
  void router.replace({ name: 'resources' })
}

async function loadParentContext() {
  const id = parentId.value
  if (isEdit.value || id === null) return
  const data = await getResource(id)
  parent.value = data
  form.typeId = data.type_id
  form.authorId = data.author_id
  currentTypeLabel.value = data.type_label ?? ''
  normalizeChildType()
}

onMounted(async () => {
  try {
    await loadOptions()
    if (resourceId.value !== null) await loadExisting(resourceId.value)
    else await loadParentContext()
  } catch (cause) {
    setError(cause)
  }
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>{{ heading }}</h1>
        <p class="sub">{{ isEdit ? '修改后会写一条编辑日志' : '编号在保存时按类型自动生成' }}</p>
      </div>
      <div class="acts">
        <el-button @click="leave">返回列表</el-button>
      </div>
    </header>

    <section class="form-content">
      <el-form class="card-form" label-position="top" @submit.prevent="save">
        <div class="codestrip">
          <span class="lab">编号</span>
          <el-input
            data-test="code"
            class="pcode"
            :model-value="code || '保存后自动生成'"
            readonly
          />
        </div>

        <el-alert
          v-if="error"
          class="error"
          :title="error"
          type="error"
          :closable="false"
          show-icon
        />

        <el-form-item v-if="isChild" label="上级资源">
          <el-input
            data-test="parent"
            :model-value="parent ? parent.code + ' ' + parent.title : ''"
            readonly
          />
        </el-form-item>

        <ResourceFields
          v-model:title="form.title"
          v-model:type-id="form.typeId"
          v-model:alias="form.alias"
          v-model:author-id="form.authorId"
          v-model:date="form.date"
          v-model:cover-path="form.coverPath"
          v-model:correction-id="form.correctionId"
          v-model:file-path="form.filePath"
          v-model:remark="form.remark"
          :type-options="typeOptions"
          :author-options="authorOptions"
          :correction-options="corrections"
          :type-hint="typeHint"
          :file-hint="fileHint"
          @type-change="onTypeChange"
          @file-picked="onFilePicked"
          @error="error = $event"
        />

        <ExtraFieldSection v-model="extras" :type-id="form.typeId" />

        <footer class="form-foot">
          <el-button @click="leave">取消</el-button>
          <el-button
            data-test="save"
            type="primary"
            native-type="submit"
            :disabled="!canSubmit"
            :loading="submitting"
          >
            保存
          </el-button>
        </footer>
      </el-form>
    </section>
  </AppShell>
</template>
