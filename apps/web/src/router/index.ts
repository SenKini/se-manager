import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/resources',
  },
  {
    path: '/resources',
    name: 'resources',
    component: () => import('@/features/resource/pages/ResourceListView.vue'),
  },
  {
    path: '/resources/new',
    name: 'resource-new',
    component: () => import('@/features/resource/pages/ResourceFormView.vue'),
  },
  {
    path: '/resources/:id(\\d+)/children',
    name: 'resource-children',
    component: () => import('@/features/resource/pages/ResourceChildrenView.vue'),
  },
  {
    path: '/resources/:id(\\d+)/edit',
    name: 'resource-edit',
    component: () => import('@/features/resource/pages/ResourceFormView.vue'),
  },
  {
    path: '/downloads',
    name: 'downloads',
    component: () => import('@/features/download/pages/DownloadListView.vue'),
  },
  {
    path: '/downloads/new',
    name: 'download-new',
    component: () => import('@/features/download/pages/DownloadFormView.vue'),
  },
  {
    path: '/downloads/:id(\\d+)/edit',
    name: 'download-edit',
    component: () => import('@/features/download/pages/DownloadFormView.vue'),
  },
  {
    path: '/authors',
    name: 'authors',
    component: () => import('@/features/author/pages/AuthorListView.vue'),
  },
  {
    path: '/configs',
    name: 'configs',
    component: () => import('@/features/config/pages/ConfigListView.vue'),
  },
  {
    path: '/archive',
    name: 'archive',
    component: () => import('@/features/archive/pages/ArchiveEntryView.vue'),
  },
  {
    path: '/archive/downloads',
    name: 'archive-downloads',
    component: () => import('@/features/archive/pages/ArchiveDownloadsView.vue'),
  },
  {
    path: '/archive/scan',
    name: 'archive-scan',
    component: () => import('@/features/archive/pages/ArchiveScanView.vue'),
  },
  {
    path: '/archive/review',
    name: 'archive-review',
    component: () => import('@/features/archive/pages/ArchiveReviewView.vue'),
  },
  {
    path: '/reconcile',
    name: 'reconcile',
    component: () => import('@/features/reconcile/pages/ReconcileRunView.vue'),
  },
  {
    path: '/reconcile/result',
    name: 'reconcile-result',
    component: () => import('@/features/reconcile/pages/ReconcileResultView.vue'),
  },
  {
    path: '/dictionaries',
    name: 'dictionaries',
    component: () => import('@/features/dictionary/pages/DictionaryView.vue'),
  },
  {
    path: '/fields',
    name: 'fields',
    component: () => import('@/features/field/pages/FieldListView.vue'),
  },
  {
    path: '/import',
    name: 'import',
    component: () => import('@/features/impexp/pages/ImportView.vue'),
  },
  {
    path: '/logs',
    name: 'logs',
    component: () => import('@/features/log/pages/LogListView.vue'),
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
  },
]

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})
