import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join } from 'node:path'

import { repoRoot } from './python.mjs'

const isWindows = process.platform === 'win32'
const venvPython = join(
  repoRoot,
  '.venv',
  isWindows ? 'Scripts' : 'bin',
  isWindows ? 'python.exe' : 'python',
)

function run(command, args) {
  console.log('+ ' + command + ' ' + args.join(' '))
  const result = spawnSync(command, args, {
    cwd: repoRoot,
    stdio: ['ignore', 'inherit', 'inherit'],
    env: { ...process.env, PIP_DISABLE_PIP_VERSION_CHECK: '1', PIP_NO_INPUT: '1' },
  })
  if (result.status !== 0) {
    process.exit(result.status ?? 1)
  }
}

if (!existsSync(venvPython)) {
  const python = process.env.SE_PYTHON ?? (isWindows ? 'python' : 'python3')
  run(python, ['-m', 'venv', '.venv'])
}

run(venvPython, ['-m', 'pip', 'install', '--upgrade', 'pip'])
// 先装构建后端，再用 --no-build-isolation 做可编辑安装：pip 的隔离构建环境
// 在某些受限沙箱/公司网络下会卡住，而 hatchling 本身很轻量。
run(venvPython, ['-m', 'pip', 'install', 'hatchling>=1.26', 'editables'])
run(venvPython, ['-m', 'pip', 'install', '--no-build-isolation', '-e', 'apps/api[dev]', '--no-input'])