// A small in-memory stand-in for Supabase: the REST calls the backend makes, plus the auth check.
// It enforces the same unique keys as the real tables. It does not run SQL: the SQL is tested on real Postgres (sql-test.sh).
export const SECRET = 'service-secret-for-tests'
const ORIGIN = 'https://fake-project.supabase.co'

export function installFake({ missingTables = false } = {}) {
  const tables = { rf_businesses: [], rf_events: [], rf_followups: [] }
  const calls = []
  let eventId = 1
  const tokens = { 'admin-token': 'admin@example.com', 'stranger-token': 'stranger@example.com' }
  const orig = globalThis.fetch

  const resp = (data, status = 200) => new Response(data === undefined ? null : JSON.stringify(data), { status, headers: { 'content-type': 'application/json' } })
  const matches = (row, key, expr) => {
    const [op, ...rest] = expr.split('.'); const val = rest.join('.')
    const cell = row[key]
    if (op === 'eq') return String(cell) === val
    if (op === 'in') return val.replace(/^\(|\)$/g, '').split(',').includes(String(cell))
    return true
  }

  globalThis.fetch = async (url, init = {}) => {
    const u = new URL(url)
    if (u.origin !== ORIGIN) return orig(url, init)
    const headers = new Headers(init.headers || {})
    calls.push({ method: init.method || 'GET', path: u.pathname + u.search })

    if (u.pathname === '/auth/v1/user') {
      const token = /^Bearer\s+(\S+)$/i.exec(headers.get('authorization') || '')?.[1]
      return tokens[token] ? resp({ email: tokens[token] }) : resp({ error: 'bad token' }, 401)
    }
    if (!u.pathname.startsWith('/rest/v1/')) return resp({}, 404)
    // Only the Worker's secret key may touch these tables
    if (headers.get('apikey') !== SECRET || headers.get('authorization') !== `Bearer ${SECRET}`) return resp({ code: '42501', message: 'permission denied' }, 401)
    if (missingTables) return resp({ code: 'PGRST205', message: 'Could not find the table' }, 404)

    const name = u.pathname.replace('/rest/v1/', '')
    const table = tables[name]
    if (!table) return resp({ code: 'PGRST205' }, 404)
    const method = init.method || 'GET'
    const prefer = headers.get('prefer') || ''
    const filters = [...u.searchParams.entries()].filter(([k]) => !['select', 'order', 'limit', 'on_conflict', 'offset'].includes(k))
    const pick = () => table.filter(r => filters.every(([k, v]) => matches(r, k, v)))

    if (method === 'POST') {
      const body = JSON.parse(init.body)
      const rows = Array.isArray(body) ? body : [body]
      const added = []
      for (const input of rows) {
        const row = { ...input }
        if (name === 'rf_businesses') {
          const clash = table.find(r => r.dedupe_key === row.dedupe_key) ? 'rf_businesses_dedupe_key_key' : table.find(r => r.reference === row.reference) ? 'rf_businesses_reference_key' : null
          if (clash) {
            if (prefer.includes('ignore-duplicates')) continue
            return resp({ code: '23505', message: `duplicate key value violates unique constraint "${clash}"`, details: `Key (${clash.includes('dedupe') ? 'dedupe_key' : 'reference'}) already exists.` }, 409)
          }
          Object.assign(row, { id: crypto.randomUUID(), created_at: new Date(Date.now() + table.length).toISOString(), updated_at: new Date().toISOString() })
        } else {
          Object.assign(row, { id: eventId++, created_at: new Date(Date.now() + eventId).toISOString() })
        }
        table.push(row); added.push(row)
      }
      return prefer.includes('return=representation') ? resp(added, 201) : resp(undefined, 201)
    }
    if (method === 'GET') {
      let rows = pick()
      const order = u.searchParams.get('order')
      if (order) { const [col, dir] = order.split('.'); rows = [...rows].sort((a, b) => (a[col] < b[col] ? -1 : a[col] > b[col] ? 1 : 0) * (dir === 'desc' ? -1 : 1)) }
      const limit = Number(u.searchParams.get('limit') || 1000); rows = rows.slice(0, limit)
      const sel = u.searchParams.get('select') || '*'
      if (sel !== '*') { const cols = sel.split(','); rows = rows.map(r => Object.fromEntries(cols.map(c => [c, r[c]]))) }
      return resp(rows)
    }
    if (method === 'PATCH') {
      const patch = JSON.parse(init.body); const rows = pick()
      rows.forEach(r => { Object.assign(r, patch, { updated_at: new Date().toISOString() }) })
      return prefer.includes('return=representation') ? resp(rows) : resp(undefined, 204)
    }
    if (method === 'DELETE') {
      const rows = pick()
      for (const r of rows) table.splice(table.indexOf(r), 1)
      if (name === 'rf_businesses') rows.forEach(r => { tables.rf_events.forEach(e => { if (e.business_id === r.id) e.business_id = null }); tables.rf_followups = tables.rf_followups.filter(f => f.business_id !== r.id) })
      return resp(undefined, 204)
    }
    return resp({}, 405)
  }
  return { tables, calls, tokens, restore: () => { globalThis.fetch = orig } }
}
