#!/usr/bin/env node
// Generate the frontend API types from the backend's OpenAPI schema.
//
//   node scripts/types.mjs          write frontend/openapi.json and frontend/src/api/schema.d.ts
//   node scripts/types.mjs --check  regenerate into a temp folder and compare with the files in the repo
//
// No shell is used, so paths with spaces or non-ASCII characters (e.g. the Windows temp folder) work.

import { spawnSync } from 'node:child_process'
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const repoDir = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const backendDir = join(repoDir, 'backend')
const frontendDir = join(repoDir, 'frontend')
const targets = {
  openapi: join(frontendDir, 'openapi.json'),
  schema: join(frontendDir, 'src', 'api', 'schema.d.ts'),
}

function openapiTypescriptCli() {
  const require = createRequire(join(frontendDir, 'package.json'))
  const packageJson = require.resolve('openapi-typescript/package.json')
  const { bin } = JSON.parse(readFileSync(packageJson, 'utf8'))
  return join(dirname(packageJson), typeof bin === 'string' ? bin : bin['openapi-typescript'])
}

function run(command, args) {
  const result = spawnSync(command, args, { cwd: repoDir, encoding: 'utf8' })
  if (result.error || result.status !== 0) {
    process.stderr.write(result.stdout ?? '')
    process.stderr.write(result.stderr ?? '')
    if (result.error) process.stderr.write(`${result.error.message}\n`)
    process.stderr.write(`Komento epäonnistui: ${command} ${args.join(' ')}\n`)
    process.exit(result.status || 1)
  }
}

function generate(openapiPath, schemaPath) {
  run('uv', ['run', '--directory', backendDir, 'python', 'scripts/export_openapi.py', openapiPath])
  run(process.execPath, [openapiTypescriptCli(), openapiPath, '--output', schemaPath])
}

const normalize = (text) => text.replace(/\r\n/g, '\n')

function check() {
  const tempDir = mkdtempSync(join(tmpdir(), 'sijaisapu-types-'))
  try {
    const fresh = { openapi: join(tempDir, 'openapi.json'), schema: join(tempDir, 'schema.d.ts') }
    generate(fresh.openapi, fresh.schema)

    const stale = Object.keys(targets).filter(
      (key) =>
        !existsSync(targets[key]) ||
        normalize(readFileSync(targets[key], 'utf8')) !== normalize(readFileSync(fresh[key], 'utf8')),
    )
    for (const key of stale) {
      const file = relative(repoDir, targets[key]).replaceAll('\\', '/')
      process.stderr.write(`API-tyypit ovat vanhentuneet: ${file}. Aja: npm run types\n`)
    }
    if (stale.length > 0) process.exit(1)
    process.stdout.write('API-tyypit ovat ajan tasalla.\n')
  } finally {
    rmSync(tempDir, { recursive: true, force: true })
  }
}

if (process.argv.includes('--check')) {
  check()
} else {
  generate(targets.openapi, targets.schema)
  process.stdout.write('API-tyypit generoitu: frontend/openapi.json, frontend/src/api/schema.d.ts\n')
}
