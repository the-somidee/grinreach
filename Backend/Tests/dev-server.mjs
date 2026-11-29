// A local stand-in for thesomidee.com so the two pages can be tried in a real browser:
//   node Backend/Tests/dev-server.mjs [port]      then open http://localhost:PORT/grinreach/register/ and /admin/
// It serves the built pages, runs the REAL route code (Backend/Source/routes.js) against an in-memory copy of the database,
// and fakes Supabase's sign-in. Admin sign-in for the demo: admin@example.com / correct horse. Nothing here touches a real database.
import http from 'node:http'
import { readFileSync, mkdtempSync, mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { installFake, SECRET } from './fake-supabase.mjs'
import { loadRoutes } from './stage.mjs'

const here = dirname(fileURLToPath(import.meta.url))
const port = Number(process.argv[2] || 8790)
const fake = installFake()
const rf = await loadRoutes()
const ENV = { SUPABASE_SECRET_KEY: SECRET, ADMIN_EMAILS: 'admin@example.com' }

const site = mkdtempSync(join(tmpdir(), 'rf-site-'))
for (const d of ['register', 'admin']) mkdirSync(join(site, 'grinreach', d), { recursive: true })
const cfg = JSON.stringify({ url: `http://localhost:${port}/supabase`, key: 'anon-key-for-tests' })
writeFileSync(join(site, 'grinreach/register/index.html'), readFileSync(join(here, '../Build/register.html')))
writeFileSync(join(site, 'grinreach/admin/index.html'), readFileSync(join(here, '../Build/admin.html'), 'utf8').replace('/*RF_CONFIG*/ {}', cfg))
writeFileSync(join(site, 'grinreach/favicon.svg'), '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8"><circle cx="4" cy="4" r="3" fill="#ffd21f"/></svg>')

// The same security headers the site will send for these pages (Backend/Source/headers.rf), with the sign-in service
// set to this server, so the pages are tested under the real policy.
const rules = []
for (const block of readFileSync(join(here, '../Source/headers.rf'), 'utf8').split(/\n(?=\/)/)) {
  const [prefix, ...lines] = block.trim().split('\n')
  rules.push({ prefix: prefix.replace(/\*$/, ''), headers: Object.fromEntries(lines.map(l => { const i = l.indexOf(':'); return [l.slice(0, i).trim(), l.slice(i + 1).trim().replace('{{SUPABASE_URL}}', `http://localhost:${port}`)] })) })
}
const headersFor = path => Object.assign({}, ...rules.filter(r => path.startsWith(r.prefix)).map(r => r.headers))

async function app(request) {
  const path = new URL(request.url).pathname
  const pub = path.startsWith('/api/rf/admin/') ? null : await rf.publicRoute(request, ENV, path)
  if (pub) return pub
  const user = await rf.auth.getUser(request)
  if (!user) return Response.json({ error: 'Please sign in again.' }, { status: 401 })
  if (!rf.auth.isAdmin(user, ENV)) return Response.json({ error: 'Not allowed' }, { status: 403 })
  return rf.adminRoute(request, ENV, path, user)
}

http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://localhost:${port}`)
    const chunks = []; for await (const c of req) chunks.push(c)
    const body = Buffer.concat(chunks)
    if (url.pathname === '/supabase/auth/v1/token' && req.method === 'POST') {
      const { email, password } = JSON.parse(body.toString() || '{}')
      const ok = (email === 'admin@example.com' && password === 'correct horse') ? 'admin-token' : (email === 'stranger@example.com' && password === 'pw') ? 'stranger-token' : null
      res.writeHead(ok ? 200 : 400, { 'content-type': 'application/json' })
      return res.end(JSON.stringify(ok ? { access_token: ok, expires_in: 3600 } : { error: 'invalid_grant' }))
    }
    if (url.pathname === '/__fake/reset') { fake.tables.rf_businesses.length = 0; fake.tables.rf_events.length = 0; res.writeHead(204); return res.end() }
    if (url.pathname === '/__fake/tables') { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify(fake.tables)) }
    if (url.pathname.startsWith('/api/rf/')) {
      const headers = {}; for (const [k, v] of Object.entries(req.headers)) headers[k] = String(v)
      const r = await app(new Request(`http://localhost:${port}${req.url}`, { method: req.method, headers, body: ['GET', 'HEAD'].includes(req.method) ? undefined : body }))
      res.writeHead(r.status, Object.fromEntries(r.headers)); return res.end(Buffer.from(await r.arrayBuffer()))
    }
    let p = url.pathname.endsWith('/') ? url.pathname + 'index.html' : url.pathname
    try { const data = readFileSync(join(site, p)); res.writeHead(200, { 'content-type': p.endsWith('.html') ? 'text/html; charset=utf-8' : 'image/svg+xml', ...headersFor(p) }); res.end(data) }
    catch { res.writeHead(404); res.end('Not found') }
  } catch (e) { console.error(e); res.writeHead(500); res.end('error') }
}).listen(port, () => console.log(`GrinReach backend demo on http://localhost:${port}/grinreach/register/ and /admin/`))
