import { mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { describe, expect, it } from 'vitest'

import App from '@/App.vue'
import NotFoundView from '@/views/NotFoundView.vue'

describe('app shell', () => {
  it('渲染路由匹配到的视图', async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: '/:pathMatch(.*)*', component: NotFoundView }],
    })
    await router.push('/missing')
    await router.isReady()

    const wrapper = mount(App, { global: { plugins: [router] } })

    expect(wrapper.text()).toContain('页面不存在')
  })
})
