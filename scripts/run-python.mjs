import { spawnSync } from 'node:child_process'
import { resolvePython, repoRoot } from './python.mjs'

const [script, ...args] = process.argv.slice(2)

if (!script) {
  console.error('用法: node scripts/run-python.mjs <脚本路径> [参数...]')
  process.exit(1)
}

const result = spawnSync(resolvePython(), [script, ...args], {
  cwd: repoRoot,
  stdio: 'inherit',
})

process.exit(result.status ?? 1)
