import { flushPromises, mount } from '@vue/test-utils'
import ElementPlus from 'element-plus'
import { createMemoryHistory, createRouter } from 'vue-router'
import type { Component } from 'vue'
import type { RouteRecordRaw } from 'vue-router'

/** 占位页面：资源页的跳转目标只要能解析出路由即可，不需要真的渲染。 */
const blank = { template: '<div />' }

/** 资源列表与二级资源页共用的路由表。 */
export function resourceRoutes(): RouteRecordRaw[] {
  return [
    { path: '/resources', name: 'resources', component: blank },
    { path: '/resources/new', name: 'resource-new', component: blank },
    { path: '/resources/:id(\\d+)/children', name: 'resource-children', component: blank },
    { path: '/resources/:id(\\d+)/edit', name: 'resource-edit', component: blank },
  ]
}

/** 挂资源页并返回 wrapper 与 router（跳转断言用），默认从一级列表进。 */
export async function mountResourcePage(component: Component, path = '/resources') {
  const router = createRouter({ history: createMemoryHistory(), routes: resourceRoutes() })
  await router.push(path)
  await router.isReady()
  const wrapper = mount(component, {
    attachTo: document.body,
    global: { plugins: [router, ElementPlus] },
  })
  await flushPromises()
  return { wrapper, router }
}
