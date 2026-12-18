import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'
import { describe, expect, it, vi } from 'vitest'

import DateField from '@/components/DateField.vue'
import * as resourceApi from '@/features/resource/api'
import ResourceFilePathField from '@/features/resource/components/ResourceFilePathField.vue'
import ResourceFormView from '@/features/resource/pages/ResourceFormView.vue'
import { animeParent, episodeChild, resourceFixture as resource } from './support/resourceFixtures'

vi.mock('@/features/field/api', () => ({
  listFields: vi.fn(async () => [
    {
      id: 9,
      type_id: 201,
      key: 'pages',
      label: '页数',
      type: 'number',
      sort_order: 0,
      value_count: 0,
    },
  ]),
}))

const DICTIONARY_TREE = vi.hoisted(() => ({
  count: 3,
  roots: [
    {
      id: 2,
      parent_id: null,
      key: 'RESOURCE_TYPE',
      value: null,
      label: '资源类型',
      depth: 1,
      builtin: true,
      children: [
        {
          id: 201,
          parent_id: 2,
          key: 'COMIC',
          value: null,
          label: '漫画',
          depth: 2,
          builtin: true,
          children: [],
        },
        {
          id: 203,
          parent_id: 2,
          key: 'ANIME',
          value: null,
          label: '动画',
          depth: 2,
          builtin: true,
          children: [
            {
              id: 606,
              parent_id: 203,
              key: 'episode',
              value: null,
              label: '剧集',
              depth: 3,
              builtin: true,
              children: [],
            },
          ],
        },
      ],
    },
  ],
}))

vi.mock('@/features/dictionary/api', () => ({
  fetchTree: vi.fn(async () => DICTIONARY_TREE),
  listOptions: vi.fn(async () => [
    { id: 201, parent_id: 2, key: 'COMIC', value: null, label: '漫画', depth: 2, builtin: true },
  ]),
}))

vi.mock('@/features/author/api', () => ({
  listAuthorOptions: vi.fn(async () => [{ id: 1, name: '新房昭之' }]),
}))

vi.mock('@/features/resource/api', () => ({
  getResource: vi.fn(),
  createResource: vi.fn(),
  updateResource: vi.fn(),
  pickFile: vi.fn(),
  pickDirectory: vi.fn(),
}))

const api = vi.mocked(resourceApi)

const routes: RouteRecordRaw[] = [
  { path: '/resources', name: 'resources', component: { template: '<div />' } },
  { path: '/resources/new', name: 'resource-new', component: ResourceFormView },
  { path: '/resources/:id(\\d+)/edit', name: 'resource-edit', component: ResourceFormView },
  {
    path: '/resources/:id(\\d+)/children',
    name: 'resource-children',
    component: { template: '<div />' },
  },
  { path: '/logs', name: 'logs', component: { template: '<div />' } },
]

async function mountForm(path: string) {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push(path)
  await router.isReady()
  const wrapper = mount(ResourceFormView, { global: { plugins: [router, ElementPlus] } })
  await flushPromises()
  return { wrapper, router }
}

describe('ResourceFormView', () => {
  it('标题为空时禁用提交', async () => {
    const { wrapper } = await mountForm('/resources/new')
    expect(wrapper.get('[data-test="save"]').attributes('disabled')).toBeDefined()

    await wrapper.get('[data-test="title"]').setValue('新资源')
    expect(wrapper.get('[data-test="save"]').attributes('disabled')).toBeUndefined()
  })

  it('保存成功后回到列表', async () => {
    api.createResource.mockResolvedValue(resource())
    const { wrapper, router } = await mountForm('/resources/new')

    await wrapper.get('[data-test="title"]').setValue('新资源')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.createResource).toHaveBeenCalledWith(expect.objectContaining({ title: '新资源' }))
    expect(router.currentRoute.value.name).toBe('resources')
  })

  it('编辑时编号只读且回填', async () => {
    api.getResource.mockResolvedValue(resource())
    const { wrapper } = await mountForm('/resources/1/edit')

    const code = wrapper.get('[data-test="code"]')
    expect((code.element as HTMLInputElement).value).toBe('COMIC_000001')
    expect(code.attributes('readonly')).toBeDefined()
    expect((wrapper.get('[data-test="title"]').element as HTMLInputElement).value).toBe('旧标题')
  })
})

describe('ResourceFormView 封面选择', () => {
  it('点「选择文件」后回填封面路径', async () => {
    api.pickFile.mockResolvedValue('D:/covers/cover.png')
    const { wrapper } = await mountForm('/resources/new')

    await wrapper.get('[data-test="pick-cover"]').trigger('click')
    await flushPromises()

    expect(api.pickFile).toHaveBeenCalledWith(
      expect.objectContaining({ filterPattern: expect.stringContaining('*.png') as string }),
    )
    expect((wrapper.get('[data-test="cover"]').element as HTMLInputElement).value).toBe(
      'D:/covers/cover.png',
    )
  })

  it('选择文件被取消时保持原值', async () => {
    api.pickFile.mockResolvedValue(null)
    const { wrapper } = await mountForm('/resources/new')

    await wrapper.get('[data-test="cover"]').setValue('existing.png')
    await wrapper.get('[data-test="pick-cover"]').trigger('click')
    await flushPromises()

    expect((wrapper.get('[data-test="cover"]').element as HTMLInputElement).value).toBe(
      'existing.png',
    )
  })
})

describe('ResourceFormView 选择路径自动填标题', () => {
  async function pickPath(
    wrapper: Awaited<ReturnType<typeof mountForm>>['wrapper'],
    kind: 'file' | 'dir',
  ) {
    const field = wrapper.findComponent(ResourceFilePathField)
    await field.findComponent({ name: 'ElDropdown' }).vm.$emit('command', kind)
    await flushPromises()
  }

  it('选择文件后回填路径并把标题填成去掉扩展名的文件名', async () => {
    api.pickFile.mockResolvedValue('D:/media/作品 第一话.cbz')
    const { wrapper } = await mountForm('/resources/new')

    await pickPath(wrapper, 'file')

    expect((wrapper.get('[data-test="file-path"]').element as HTMLInputElement).value).toBe(
      'D:/media/作品 第一话.cbz',
    )
    expect((wrapper.get('[data-test="title"]').element as HTMLInputElement).value).toBe(
      '作品 第一话',
    )
  })

  it('选择目录后标题保留目录原名里的点', async () => {
    api.pickDirectory.mockResolvedValue('D:/media/合集.v1')
    const { wrapper } = await mountForm('/resources/new')

    await pickPath(wrapper, 'dir')

    expect((wrapper.get('[data-test="title"]').element as HTMLInputElement).value).toBe(
      '合集.v1',
    )
  })

  it('已经手填标题时不覆盖', async () => {
    api.pickFile.mockResolvedValue('D:/media/作品.cbz')
    const { wrapper } = await mountForm('/resources/new')
    await wrapper.get('[data-test="title"]').setValue('自定义标题')

    await pickPath(wrapper, 'file')

    expect((wrapper.get('[data-test="title"]').element as HTMLInputElement).value).toBe(
      '自定义标题',
    )
  })
})

describe('ResourceFormView 扩展字段', () => {
  it('按字段类型渲染输入并在保存时提交扩展值', async () => {
    api.getResource.mockResolvedValue(
      resource({
        extras: [
          {
            field_id: 9,
            field_key: 'pages',
            field_label: '页数',
            field_type: 'number',
            value: '120',
          },
        ],
      }),
    )
    api.updateResource.mockResolvedValue(resource())
    const { wrapper } = await mountForm('/resources/1/edit')

    expect(wrapper.text()).toContain('扩展字段')
    expect(wrapper.text()).toContain('页数')
    const numberInput = wrapper.find('.el-input-number input')
    expect(numberInput.exists()).toBe(true)
    expect((numberInput.element as HTMLInputElement).value).toBe('120')

    await numberInput.setValue('130')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.updateResource).toHaveBeenCalledWith(
      1,
      expect.objectContaining({ extras: [{ field_id: 9, value: '130' }] }),
    )
  })
})

describe('ResourceFormView 二级资源', () => {
  it('从父资源进入时继承类型并提交 parent_id', async () => {
    api.getResource.mockResolvedValue(resource({ id: 7, code: 'COMIC_000007', title: '父资源' }))
    api.createResource.mockResolvedValue(resource({ parent_id: 7, level: 1 }))
    const { wrapper } = await mountForm('/resources/new?parent_id=7')

    expect(wrapper.text()).toContain('新增二级资源')
    const parentInput = wrapper.get('[data-test="parent"]')
    expect((parentInput.element as HTMLInputElement).value).toContain('COMIC_000007')

    await wrapper.get('[data-test="title"]').setValue('第一话')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.createResource).toHaveBeenCalledWith(
      expect.objectContaining({ parent_id: 7, type_id: 201, title: '第一话' }),
    )
  })

  it('上级有二级类型时只能选二级类型，并继承上级作者与返回二级列表', async () => {
    api.getResource.mockResolvedValue(animeParent({ author_id: 3, author_name: '测试作者' }))
    api.createResource.mockResolvedValue(resource({ parent_id: 7, level: 1 }))
    const { wrapper, router } = await mountForm('/resources/new?parent_id=7')

    expect(wrapper.text()).toContain('剧集')
    await wrapper.get('[data-test="title"]').setValue('第一话')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.createResource).toHaveBeenCalledWith(
      expect.objectContaining({ parent_id: 7, type_id: 606, author_id: 3, title: '第一话' }),
    )
    expect(router.currentRoute.value.name).toBe('resource-children')
    expect(router.currentRoute.value.params.id).toBe('7')
  })
})

describe('ResourceFormView 二级资源编辑', () => {
  it('编辑三级类型（606）时显示标签而不是裸数字', async () => {
    const child = episodeChild()
    const parent = animeParent()
    api.getResource.mockImplementation(async (id: number) => (id === 8 ? child : parent))
    api.updateResource.mockResolvedValue(child)
    const { wrapper } = await mountForm('/resources/8/edit')

    expect(wrapper.text()).toContain('剧集')
    expect(wrapper.text()).not.toContain('606')

    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.updateResource).toHaveBeenCalledWith(8, expect.objectContaining({ type_id: 606 }))
  })

  it('编辑二级资源保存后回到所属二级资源列表', async () => {
    const child = episodeChild()
    const parent = animeParent()
    api.getResource.mockImplementation(async (id: number) => (id === 8 ? child : parent))
    api.updateResource.mockResolvedValue(child)
    const { wrapper, router } = await mountForm('/resources/8/edit')

    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('resource-children')
    expect(router.currentRoute.value.params.id).toBe('7')
  })
})

describe('ResourceFormView 保存提示', () => {
  it('保存成功提示「已保存」，改动输入后旧报错消失', async () => {
    api.createResource.mockRejectedValueOnce(new Error('标题不能为空'))
    api.createResource.mockResolvedValue(resource())
    const { wrapper } = await mountForm('/resources/new')

    await wrapper.get('[data-test="title"]').setValue('x')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper.get('.error').text()).toContain('标题不能为空')

    await wrapper.get('[data-test="title"]').setValue('xy')
    await flushPromises()
    expect(wrapper.find('.error').exists()).toBe(false)

    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(document.body.textContent).toContain('已保存')
  })

  it('保存后回列表用 replace，浏览器 back 不会退回编辑页', async () => {
    api.createResource.mockResolvedValue(resource())
    const { wrapper, router } = await mountForm('/resources/new')
    const replace = vi.spyOn(router, 'replace')

    await wrapper.get('[data-test="title"]').setValue('新资源')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(replace).toHaveBeenCalledWith({ name: 'resources' })
    replace.mockRestore()
  })
})

describe('ResourceFormView 错误处理', () => {
  it('接口报错时显示错误信息', async () => {
    api.createResource.mockRejectedValue(new Error('标题不能为空'))
    const { wrapper } = await mountForm('/resources/new')

    await wrapper.get('[data-test="title"]').setValue('x')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('.error').text()).toContain('标题不能为空')
  })

  it('回显的非法日期会拦住保存，不允许原样提交', async () => {
    api.getResource.mockResolvedValue(resource({ date: '2025-13-45' }))
    const { wrapper } = await mountForm('/resources/1/edit')

    // 回显值可能已被日期控件规范化掉，这里重新写一遍，确保提交时表单里确实是这个脏值。
    wrapper.findComponent(DateField).vm.$emit('update:modelValue', '2025-13-45')
    await flushPromises()
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(api.updateResource).not.toHaveBeenCalled()
    expect(wrapper.get('.error').text()).toContain('日期不合法：2025-13-45')
  })
})
