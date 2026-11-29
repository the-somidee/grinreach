// GrinReach backend routes, for the Worker behind thesomidee.com (worker/rf/).
//
//   Public (no sign-in)                          Admin (signed in, and an ADMIN_EMAILS account)
//   GET  /api/rf/status                          GET  /api/rf/admin/overview
//   POST /api/rf/register                        GET  /api/rf/admin/businesses
//                                                GET  /api/rf/admin/business?id=
//                                                POST /api/rf/admin/status   { id, status, note }
//                                                POST /api/rf/admin/note     { id, note }
//                                                POST /api/rf/admin/rescreen { id? }
//                                                POST /api/rf/admin/delete   { id }
//                                                POST /api/rf/admin/demo     { action: "load" | "clear" }
//                                                GET  /api/rf/admin/export
import { json } from '../auth.js'
import { COUNTRIES } from './context.js'
import { process as runPipeline, screen, summarise, toCsv, dedupeKey, nextStates, STATUSES, RULES, WEIGHTS, TIERS, THRESHOLDS, RULES_VERSION, CONSENT_VERSION, MIN_COMPLETENESS } from './core.js'
import { demoInputs } from './demo.js'
import { validateFollowup, followupResult, summarisePilot } from './pilot.js'
import { db, NotReady, Conflict } from './db.js'

const MAX_BODY = 20000
const ID = /^[0-9a-f-]{36}$/i
const REF_CHARS = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789' // no 0, 1, I, L, O: easy to read out loud

const reference = (prefix = 'RF-') => {
  const b = crypto.getRandomValues(new Uint8Array(6))
  return prefix + [...b].map(x => REF_CHARS[x % REF_CHARS.length]).join('')
}

// A small brake on repeat sign-ups from one place. Per Worker instance only, so it slows bots rather than
// stopping them: add a Cloudflare rate-limiting rule on /api/rf/register for a hard limit (see README).
const seen = new Map()
function tooMany(request) {
  const ip = request.headers.get('cf-connecting-ip') || 'unknown'
  const now = Date.now()
  const hits = (seen.get(ip) || []).filter(t => now - t < 10 * 60 * 1000)
  hits.push(now); seen.set(ip, hits)
  if (seen.size > 5000) seen.clear()
  return hits.length > 6
}

async function readJson(request) {
  const raw = await request.text()
  if (raw.length > MAX_BODY) return { tooBig: true }
  try { const v = JSON.parse(raw); return { value: v && typeof v === 'object' ? v : null } } catch { return { value: null } }
}

let readyCache = { at: 0, ok: false }
async function isOpen(env) {
  if (Date.now() - readyCache.at < 30000) return readyCache.ok
  let ok = false
  try { ok = await db.ready(env) } catch (e) { if (!e.notReady) console.error('rf ready check', e.message) }
  readyCache = { at: Date.now(), ok }
  return ok
}

// ---- public -----------------------------------------------------------------
export async function publicRoute(request, env, path) {
  if (path === '/api/rf/status' && request.method === 'GET') return json({ open: await isOpen(env), rules_version: RULES_VERSION })

  if (path === '/api/rf/register' && request.method === 'POST') {
    if (tooMany(request)) return json({ error: 'Too many sign-ups from here just now. Please try again in a few minutes.' }, 429)
    const body = await readJson(request)
    if (body.tooBig) return json({ error: 'That submission is too large.' }, 413)
    if (!body.value) return json({ error: 'Invalid form' }, 400)
    // Honeypot: people never see this field, bots fill it in. Pretend it worked.
    if (body.value.botField) return json({ ok: true, reference: reference() }, 201)

    const result = runPipeline(body.value, COUNTRIES)
    if (!result.ok) return json({ error: 'Please check the highlighted answers.', fields: result.errors }, 400)
    if (!(await isOpen(env))) return json({ error: 'Pilot sign-ups are not open yet. Please check back soon.' }, 503)

    const rec = result.record
    for (let attempt = 0; attempt < 4; attempt++) {
      const ref = reference()
      try {
        const row = await db.insert(env, { ...rec, reference: ref, dedupe_key: dedupeKey(rec), source: 'form', is_demo: false, status: 'screened', consent_at: new Date().toISOString(), consent_version: CONSENT_VERSION })
        await db.addEvents(env, [{ business_id: row.id, actor: 'registration form', kind: 'registered' }, { business_id: row.id, actor: 'pipeline', kind: 'screened', to_status: 'screened', note: `Rules ${RULES_VERSION}: priority ${rec.priority_score}, ${rec.tier}` }])
        return json({
          ok: true, reference: ref,
          first_idea: rec.screening.offer,
          next_steps: ['We have saved your details.', 'A person will look at your answers and may contact you using the details you gave.', 'This is a first idea, not an offer or an approval.'],
        }, 201)
      } catch (e) {
        if (e instanceof Conflict && e.field === 'reference') continue
        if (e instanceof Conflict) return json({ error: 'This business is already registered with those contact details. Quote your reference if you need to change anything.' }, 409)
        if (e instanceof NotReady) return json({ error: 'Pilot sign-ups are not open yet. Please check back soon.' }, 503)
        throw e
      }
    }
    return json({ error: 'Could not save your sign-up. Please try again.' }, 503)
  }
  return null
}

// ---- admin ------------------------------------------------------------------
const fail = (e) => {
  if (e instanceof NotReady) return json({ error: e.message, setup_needed: true }, 503)
  throw e
}

export async function adminRoute(request, env, path, user) {
  try {
    return await admin(request, env, path, user)
  } catch (e) {
    return fail(e)
  }
}

async function admin(request, env, path, user) {
  const actor = user.email
  const get = request.method === 'GET', post = request.method === 'POST'

  if (path === '/api/rf/admin/overview' && get) {
    // Demo records stay out of the live totals unless asked for (?demo=1)
    const all = await db.list(env)
    const withDemo = new URL(request.url).searchParams.get('demo') === '1'
    const rows = withDemo ? all : all.filter(r => !r.is_demo)
    const fu = await db.followupsAll(env).catch(() => [])
    return json({ summary: summarise(rows), pilot: summarisePilot(rows, fu), rules: rulesInfo(), demo_count: all.length - all.filter(r => !r.is_demo).length, includes_demo: withDemo })
  }
  if (path === '/api/rf/admin/businesses' && get) return json({ rows: await db.list(env), countries: COUNTRIES.map(c => ({ iso3: c.iso3, short: c.short })) })

  if (path === '/api/rf/admin/business' && get) {
    const id = new URL(request.url).searchParams.get('id') || ''
    if (!ID.test(id)) return json({ error: 'Invalid id' }, 400)
    const business = await db.get(env, id)
    if (!business) return json({ error: 'Not found' }, 404)
    const country = COUNTRIES.find(c => c.iso3 === business.country_iso3) || null
    const followups = (await db.followupsFor(env, id).catch(() => [])).map(f => ({ ...f, result: followupResult(business, f) }))
    return json({ business, events: await db.events(env, id), followups, country, next: nextStates(business.status) })
  }

  if (path === '/api/rf/admin/export' && get) {
    const withDemo = new URL(request.url).searchParams.get('demo') === '1'
    const csv = toCsv((await db.list(env)).filter(r => withDemo || !r.is_demo))
    return new Response(csv, { headers: { 'content-type': 'text/csv; charset=utf-8', 'content-disposition': 'attachment; filename="GrinReach Businesses.csv"', 'cache-control': 'no-store' } })
  }

  if (!post) return json({ error: 'Not found' }, 404)
  const body = await readJson(request)
  if (body.tooBig) return json({ error: 'Too large' }, 413)
  const b = body.value || {}

  if (path === '/api/rf/admin/status') {
    if (!ID.test(b.id || '')) return json({ error: 'Invalid id' }, 400)
    if (!STATUSES[b.status]) return json({ error: 'Unknown status' }, 400)
    const row = await db.get(env, b.id)
    if (!row) return json({ error: 'Not found' }, 404)
    if (!nextStates(row.status).includes(b.status)) return json({ error: `A business that is "${STATUSES[row.status]}" cannot move to "${STATUSES[b.status]}".` }, 409)
    const note = String(b.note || '').trim().slice(0, 2000) || null
    const updated = await db.patch(env, b.id, { status: b.status })
    await db.addEvents(env, [{ business_id: b.id, actor, kind: 'status', from_status: row.status, to_status: b.status, note }])
    return json({ ok: true, business: updated, next: nextStates(b.status) })
  }

  if (path === '/api/rf/admin/followup') {
    // The same questions asked again some months after a business took up an offer, compared with its baseline
    if (!ID.test(b.id || '')) return json({ error: 'Invalid id' }, 400)
    const row = await db.get(env, b.id)
    if (!row) return json({ error: 'Not found' }, 404)
    const v = validateFollowup(b)
    if (!v.ok) return json({ error: 'Check the highlighted answers.', errors: v.errors }, 400)
    const f = v.value
    const saved = await db.addFollowup(env, { business_id: row.id, created_by: actor, months_after: f.months, monthly_fuel_litres: f.monthly_fuel_litres, monthly_energy_spend: f.monthly_energy_spend, outage_hours_week: f.outage_hours_week, adopted_offer: f.adopted_offer, verified: f.verified, note: f.note })
    const result = followupResult(row, saved)
    await db.addEvents(env, [{ business_id: row.id, actor, kind: 'followup', note: `After ${f.months} month${f.months === 1 ? '' : 's'}: ${f.monthly_fuel_litres} litres of fuel a month (${result.basis.toLowerCase()})` }])
    return json({ ok: true, followup: { ...saved, result } })
  }

  if (path === '/api/rf/admin/note') {
    if (!ID.test(b.id || '')) return json({ error: 'Invalid id' }, 400)
    const note = String(b.note || '').trim().slice(0, 2000)
    if (!note) return json({ error: 'Write a note first.' }, 400)
    if (!(await db.get(env, b.id))) return json({ error: 'Not found' }, 404)
    await db.addEvents(env, [{ business_id: b.id, actor, kind: 'note', note }])
    return json({ ok: true })
  }

  if (path === '/api/rf/admin/rescreen') {
    // Runs today's rules again over a saved record, or over all of them a batch at a time
    // (a Worker may only make a limited number of requests per call). Send { after: <number> } to carry on.
    const BATCH = 20
    let ids, after = 0
    if (b.id) { if (!ID.test(b.id)) return json({ error: 'Invalid id' }, 400); ids = [b.id] }
    else { ids = (await db.list(env)).map(r => r.id); after = Math.max(0, parseInt(b.after, 10) || 0); ids = ids.slice(after, after + BATCH) }
    const rows = await db.getMany(env, ids)
    const events = []
    let done = 0
    for (const row of rows) {
      const ctx = COUNTRIES.find(c => c.iso3 === row.country_iso3)
      if (!ctx) continue
      const s = screen({ ...row, generator_share: row.generator_share ?? null, outage_hours_week: row.outage_hours_week ?? null, monthly_fuel_litres: row.monthly_fuel_litres ?? null, monthly_energy_spend: row.monthly_energy_spend ?? null, amount_requested: row.amount_requested ?? null }, ctx)
      await db.patch(env, row.id, { screening: s, green_score: s.scores.green, access_score: s.scores.access, readiness_score: s.scores.readiness, priority_score: s.priority_score, tier: s.tier, needs_info: s.needs_info, completeness: s.completeness, offer: s.offer, rules_version: RULES_VERSION })
      events.push({ business_id: row.id, actor, kind: 'rescreened', note: `Rules ${RULES_VERSION}: priority ${s.priority_score}, ${s.tier}` })
      done++
    }
    await db.addEvents(env, events)
    const next = b.id ? null : after + ids.length
    const total = b.id ? 1 : null
    return json({ ok: true, rescreened: done, next_after: b.id ? null : (ids.length === BATCH ? next : null), batch: BATCH, total })
  }

  if (path === '/api/rf/admin/delete') {
    // Someone asked for their details to be removed. The record goes; a note that it happened stays, with no personal data.
    if (!ID.test(b.id || '')) return json({ error: 'Invalid id' }, 400)
    const row = await db.get(env, b.id)
    if (!row) return json({ error: 'Not found' }, 404)
    await db.addEvents(env, [{ business_id: b.id, actor, kind: 'deleted', note: `Record ${row.reference} deleted${b.reason ? ': ' + String(b.reason).slice(0, 300) : ''}` }])
    await db.remove(env, b.id)
    return json({ ok: true })
  }

  if (path === '/api/rf/admin/demo') {
    if (b.action === 'clear') return json({ ok: true, removed: await db.removeDemo(env) })
    if (b.action === 'load') {
      const rows = []
      for (const input of demoInputs(40)) {
        const r = runPipeline(input, COUNTRIES)
        if (!r.ok) continue
        rows.push({ ...r.record, reference: reference('RF-D'), dedupe_key: dedupeKey(r.record), source: 'demo', is_demo: true, status: 'screened', consent_at: new Date().toISOString(), consent_version: CONSENT_VERSION })
      }
      const added = await db.insertMany(env, rows)
      await db.addEvents(env, added.flatMap(x => [{ business_id: x.id, actor: 'demo data', kind: 'registered' }, { business_id: x.id, actor: 'pipeline', kind: 'screened', to_status: 'screened' }]))
      return json({ ok: true, added: added.length })
    }
    return json({ error: 'Unknown action' }, 400)
  }
  return json({ error: 'Not found' }, 404)
}

// What the admin shows on the "How scoring works" page, straight from the rules the pipeline runs
export function rulesInfo() {
  return { version: RULES_VERSION, weights: WEIGHTS, tiers: TIERS, thresholds: THRESHOLDS, min_completeness: MIN_COMPLETENESS, rules: RULES }
}
