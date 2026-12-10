<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import AppShell from '@/components/AppShell.vue'
import SelectAllBanner from '@/components/SelectAllBanner.vue'

import { deleteFields, FIELD_TYPE_LABELS, listFields, listGroups } from '../api'
import FieldDialog from '../components/FieldDialog.vue'
import FieldGroupList from '../components/FieldGroupList.vue'
import type { FieldDefinition, FieldGroup } from '../types'

const groups = ref<FieldGroup[]>([])
const fields = ref<FieldDefinition[]>([])
const selectedId = ref<number | null>(null)
const loading = ref(false)
const error = ref('')
const dialogVisible = ref(false)
const editing = ref<FieldDefinition | null>(null)
const picked = ref<FieldDefinition[]>([])

const selected = computed(() => groups.value.find((group) => group.id === selectedId.value) ?? null)
/** 该页没有分页：全选就是当前类型下已加载的全部字段。 */
const allPicked = computed(
  () => fields.value.length > 0 && picked.value.length === fields.value.length,
)
const subtitle = computed(
  () =>
    String(groups.value.length) + ' 个资源类型 · 当前 ' + String(fields.value.length) + ' 个字段',
)

async function loadGroups() {
  groups.value = await listGroups()
  if (selectedId.value === null) selectedId.value = groups.value[0]?.id ?? null
}

async function loadFields() {
  fields.value = selectedId.value === null ? [] : await listFields(selectedId.value)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    await loadGroups()
    await loadFields()
  } catch (cause) {
    error.value = describe(cause)
  } finally {
    loading.value = false
  }
}

async function selectGroup(group: FieldGroup) {
  selectedId.value = group.id
  picked.value = []
  loading.value = true
  error.value = ''
  try {
    await loadFields()
  } catch (cause) {
    error.value = describe(cause)
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  dialogVisible.value = true
}

function openEdit(row: FieldDefinition) {
  editing.value = row
  dialogVisible.value = true
}

function onPicked(rows: FieldDefinition[]) {
  picked.value = rows
}

async function remove(ids: number[]) {
  if (!ids.length) return
  try {
    await ElMessageBox.confirm(
      '删除字段会一并删除所有资源上的该扩展值，确定继续？',
      '删除扩展字段',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
      },
    )
  } catch {
    return
  }
  error.value = ''
  try {
    const result = await deleteFields(ids)
    picked.value = []
    ElMessage.success('已删除 ' + String(result.deleted.length) + ' 个字段')
    await load()
  } catch (cause) {
    error.value = describe(cause)
  }
}

function describe(cause: unknown): string {
  return cause instanceof Error ? cause.message : String(cause)
}

onMounted(() => {
  void load()
})
</script>

<template>
  <AppShell>
    <header class="top">
      <div class="titles">
        <h1>字段</h1>
        <p class="sub">{{ subtitle }}</p>
      </div>
      <div class="acts">
        <el-button :loading="loading" @click="load">刷新</el-button>
        <el-button type="primary" :disabled="!selected" @click="openCreate">新增字段</el-button>
      </div>
    </header>

    <div class="workspace">
      <FieldGroupList :groups="groups" :selected-id="selectedId" @select="selectGroup" />

      <section class="panel">
        <div class="panel-head">
          <h3>{{ selected?.label ?? '未选择' }}</h3>
          <span class="count">共 {{ fields.length }} 个字段</span>
        </div>

        <div v-if="error" class="alert-wrap">
          <el-alert :title="error" type="error" :closable="false" show-icon />
        </div>

        <SelectAllBanner
          v-if="fields.length"
          :selected="picked.length"
          :total="fields.length"
          :all="allPicked"
          @select-all="picked = fields"
          @clear="picked = []"
        />

        <div class="batchbar">
          <span>已选 {{ picked.length }} 项</span>
          <span class="hint">删除会级联清空资源上的扩展值</span>
          <div class="right">
            <el-button
              type="danger"
              size="small"
              :disabled="picked.length === 0"
              @click="remove(picked.map((item) => item.id))"
            >
              批量删除
            </el-button>
            <el-button size="small" :disabled="picked.length === 0" @click="picked = []">
              取消选择
            </el-button>
          </div>
        </div>

        <div class="panel-body">
          <el-table
            v-auto-fit-columns
            :data="fields"
            height="100%"
            row-key="id"
            @selection-change="onPicked"
          >
            <el-table-column type="selection" width="42" />
            <el-table-column label="key" width="150">
              <template #default="{ row }">
                <span class="mono">{{ row.key }}</span>
              </template>
            </el-table-column>
            <el-table-column label="标签" min-width="160" prop="label" />
            <el-table-column label="类型" width="100">
              <template #default="{ row }">
                <el-tag size="small" effect="plain" type="info">
                  {{ FIELD_TYPE_LABELS[row.type] ?? row.type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="排序" width="80">
              <template #default="{ row }">
                <span class="mono">{{ row.sort_order }}</span>
              </template>
            </el-table-column>
            <el-table-column label="已填写" width="90">
              <template #default="{ row }">
                <span class="mono">{{ row.value_count }}</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right" align="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
                <el-button link type="danger" @click="remove([row.id])">删除</el-button>
              </template>
            </el-table-column>
            <template #empty>该资源类型还没有扩展字段，点右上角「新增字段」添加。</template>
          </el-table>
        </div>
      </section>
    </div>

    <FieldDialog
      v-model:visible="dialogVisible"
      :field="editing"
      :type-id="selectedId ?? 0"
      :type-label="selected?.label ?? ''"
      @saved="load"
    />
  </AppShell>
</template>
