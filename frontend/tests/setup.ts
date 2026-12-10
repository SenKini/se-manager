import { config } from '@vue/test-utils'

import { autoFitColumns } from '@/lib/autoFitColumns'

// 页面在 main.ts 里注册；单测直接 mount 子组件时要补上同一个指令。
config.global.directives = { 'auto-fit-columns': autoFitColumns }
