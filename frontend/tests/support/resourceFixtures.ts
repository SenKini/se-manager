import type { Resource } from '@/features/resource/types'

/** 资源夹具：默认一条漫画类一级资源，按需覆盖字段。 */
export function resourceFixture(overrides: Partial<Resource> = {}): Resource {
  return {
    id: 1,
    code: 'COMIC_000001',
    title: '旧标题',
    alias: null,
    cover_path: null,
    type_id: 201,
    type_key: 'COMIC',
    type_label: '漫画',
    author_id: null,
    author_name: null,
    correction_id: null,
    correction_label: null,
    date: null,
    file_path: null,
    file_type_id: null,
    remark: null,
    parent_id: null,
    level: 0,
    ...overrides,
  }
}

/** 二级资源：挂在「某动画」(7) 下的剧集（606）。 */
export function episodeChild(): Resource {
  return resourceFixture({
    id: 8,
    code: 'ANIME_000008',
    title: '第一话',
    type_id: 606,
    type_key: 'episode',
    type_label: '剧集',
    parent_id: 7,
    level: 1,
  })
}

/** 一级资源：动画（203），可以挂二级类型。 */
export function animeParent(overrides: Partial<Resource> = {}): Resource {
  return resourceFixture({
    id: 7,
    code: 'ANIME_000007',
    title: '某动画',
    type_id: 203,
    type_key: 'ANIME',
    type_label: '动画',
    ...overrides,
  })
}
