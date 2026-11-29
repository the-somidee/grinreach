// Builds a throwaway copy of the backend laid out the way it sits in the website repo (worker/rf next to worker/auth.js
// and src/lib/supabaseConfig.js), so the real route code runs unchanged in tests.
import { mkdtempSync, mkdirSync, copyFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const here = dirname(fileURLToPath(import.meta.url))
let count = 0

export async function loadRoutes() {
  const root = mkdtempSync(join(tmpdir(), 'rf-'))
  mkdirSync(join(root, 'worker/rf'), { recursive: true })
  mkdirSync(join(root, 'src/lib'), { recursive: true })
  writeFileSync(join(root, 'package.json'), '{"type":"module"}')
  for (const f of ['core.js', 'routes.js', 'db.js', 'demo.js', 'context.js', 'pilot.js']) copyFileSync(join(here, '../Source', f), join(root, 'worker/rf', f))
  copyFileSync(join(here, 'shims/auth.js'), join(root, 'worker/auth.js'))
  copyFileSync(join(here, 'shims/supabaseConfig.js'), join(root, 'src/lib/supabaseConfig.js'))
  // a fresh module instance every time, so the per-instance caches start empty
  const n = count++
  const routes = await import(pathToFileURL(join(root, 'worker/rf/routes.js')).href + '?n=' + n)
  const auth = await import(pathToFileURL(join(root, 'worker/auth.js')).href + '?n=' + n)
  return Object.assign({}, routes, { auth })
}

export const req = (method, path, { body, token, ip = '1.1.1.1', raw } = {}) =>
  new Request('https://thesomidee.com' + path, {
    method,
    headers: { 'content-type': 'application/json', 'cf-connecting-ip': ip, ...(token ? { authorization: 'Bearer ' + token } : {}) },
    body: raw !== undefined ? raw : body ? JSON.stringify(body) : undefined,
  })
