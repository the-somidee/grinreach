// Storage for the GrinReach backend: Supabase over its REST API, with the Worker's SUPABASE_SECRET_KEY.
// The key never reaches a browser. Row security on the tables means no other key can read or write them.
import { SUPABASE_URL } from '../../src/lib/supabaseConfig.js'

export class NotReady extends Error {
  constructor(message) { super(message); this.notReady = true }
}
export class Conflict extends Error {
  constructor(message, field) { super(message); this.conflict = true; this.field = field }
}

async function rest(env, path, { method = 'GET', body, prefer } = {}) {
  const key = env.SUPABASE_SECRET_KEY
  if (!key) throw new NotReady('SUPABASE_SECRET_KEY is not set on the Worker.')
  const res = await fetch(`${SUPABASE_URL}/rest/v1/${path}`, {
    method,
    headers: { apikey: key, Authorization: `Bearer ${key}`, 'Content-Type': 'application/json', ...(prefer ? { Prefer: prefer } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(8000),
  })
  const raw = await res.text()
  let data = null
  try { data = raw ? JSON.parse(raw) : null } catch { data = raw }
  if (res.ok) return data
  const code = data && data.code
  // The tables have not been created yet (the SQL has not been run)
  if (res.status === 404 || code === 'PGRST205' || code === '42P01') throw new NotReady('The GrinReach tables are not set up yet. Run supabase-grinreach.sql.')
  if (res.status === 409 || code === '23505') {
    const text = JSON.stringify(data)
    throw new Conflict('Already exists', /dedupe_key/.test(text) ? 'dedupe_key' : /reference/.test(text) ? 'reference' : 'unknown')
  }
  console.error('rf db error', method, path.split('?')[0], res.status, raw.slice(0, 300))
  throw new Error(`Database error ${res.status}`)
}

// The list leaves out the long screening JSON: the detail view loads it
const LIST_COLUMNS = ['id', 'reference', 'created_at', 'updated_at', 'is_demo', 'source', 'status', 'business_name', 'contact_name', 'email', 'phone', 'country_iso3', 'sector', 'employees', 'years_operating', 'has_account', 'power_sources', 'generator_share', 'outage_hours_week', 'monthly_fuel_litres', 'monthly_energy_spend', 'currency', 'finance_need', 'amount_requested', 'consent_at', 'green_score', 'access_score', 'readiness_score', 'priority_score', 'tier', 'needs_info', 'completeness', 'offer', 'rules_version'].join(',')

export const db = {
  // Is the table there and the key set? Used to tell the form whether sign-ups are open.
  async ready(env) { await rest(env, 'rf_businesses?select=id&limit=1'); return true },

  async insert(env, row) {
    const out = await rest(env, 'rf_businesses', { method: 'POST', body: row, prefer: 'return=representation' })
    return Array.isArray(out) ? out[0] : out
  },
  // Many rows at once; rows that clash on dedupe_key are skipped. Returns the rows that went in.
  async insertMany(env, rows) {
    if (!rows.length) return []
    return rest(env, 'rf_businesses?on_conflict=dedupe_key', { method: 'POST', body: rows, prefer: 'resolution=ignore-duplicates,return=representation' })
  },
  async list(env) { return (await rest(env, `rf_businesses?select=${LIST_COLUMNS}&order=created_at.desc&limit=5000`)) || [] },
  async get(env, id) { const r = await rest(env, `rf_businesses?id=eq.${encodeURIComponent(id)}&select=*`); return r && r[0] ? r[0] : null },
  // Full rows for a set of ids, in one request
  async getMany(env, ids) { if (!ids.length) return []; return (await rest(env, `rf_businesses?id=in.(${ids.map(encodeURIComponent).join(',')})&select=*`)) || [] },
  async patch(env, id, fields) {
    const r = await rest(env, `rf_businesses?id=eq.${encodeURIComponent(id)}`, { method: 'PATCH', body: fields, prefer: 'return=representation' })
    return r && r[0] ? r[0] : null
  },
  async remove(env, id) { await rest(env, `rf_businesses?id=eq.${encodeURIComponent(id)}`, { method: 'DELETE' }) },
  async demoIds(env) { return ((await rest(env, 'rf_businesses?is_demo=eq.true&select=id')) || []).map(r => r.id) },
  async removeDemo(env) {
    const ids = await db.demoIds(env)
    if (ids.length) await rest(env, `rf_events?business_id=in.(${ids.join(',')})`, { method: 'DELETE' })
    await rest(env, 'rf_businesses?is_demo=eq.true', { method: 'DELETE' })
    return ids.length
  },

  async addFollowup(env, row) { const out = await rest(env, 'rf_followups', { method: 'POST', body: row, prefer: 'return=representation' }); return Array.isArray(out) ? out[0] : out },
  async followupsFor(env, businessId) { return (await rest(env, `rf_followups?business_id=eq.${encodeURIComponent(businessId)}&select=*&order=created_at.asc`)) || [] },
  async followupsAll(env) { return (await rest(env, 'rf_followups?select=id,business_id,created_at,months_after,monthly_fuel_litres,monthly_energy_spend,outage_hours_week,adopted_offer,verified&order=created_at.desc&limit=5000')) || [] },

  async addEvents(env, events) { if (events.length) await rest(env, 'rf_events', { method: 'POST', body: events }) },
  async events(env, businessId) { return (await rest(env, `rf_events?business_id=eq.${encodeURIComponent(businessId)}&select=*&order=created_at.asc`)) || [] },
}
