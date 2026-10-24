import { existsSync } from 'node:fs'
import { spawnSync } from 'node:child_process'

import { resolvePython, repoRoot, venvBinary } from './python.mjs'

const python = resolvePython()
const pnpm = process.platform === 'win32' ? 'pnpm.cmd' : 'pnpm'
const isWindows = process.platform === 'win32'

const steps = [
  ['后端格式', python, ['-m', 'ruff', 'format', '--check', '.']],
  ['后端 lint', python, ['-m', 'ruff', 'check', '.']],
  ['后端类型', python, ['-m', 'mypy']],
  ['后端依赖方向', venvBinary('lint-imports'), []],
  ['后端体积预算', python, ['scripts/check_size.py']],
  ['后端测试', python, ['-m', 'pytest']],
  ['前端类型', pnpm, ['--dir', 'apps/web', 'typecheck']],
  ['前端 lint', pnpm, ['--dir', 'apps/web', 'lint']],
  ['前端格式', pnpm, ['--dir', 'apps/web', 'format:check']],
  ['前端测试', pnpm, ['--dir', 'apps/web', 'test']],
]

let failed = 0

for (const [label, command, args] of steps) {
  console.log('\n== ' + label + ' ==')

  if (command.endsWith('lint-imports') || command.endsWith('lint-imports.exe')) {
    if (!existsSync(command)) {
      console.error('未找到 ' + command + '，请先运行 pnpm run setup:backend')
      failed += 1
      continue
    }
  }

  const result = spawnSync(command, args, {
    cwd: repoRoot,
    stdio: 'inherit',
    shell: isWindows,
  })

  if (result.status !== 0) {
    failed += 1
  }
}

if (failed > 0) {
  console.error('\n检查失败：' + failed + ' 个步骤未通过')
  process.exit(1)
}

console.log('\n全部检查通过')
