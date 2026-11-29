// Run from the submission folder: node --test Backend/Tests/*.test.mjs
import test from 'node:test'
import assert from 'node:assert/strict'
import { installFake, SECRET } from './fake-supabase.mjs'
import { loadRoutes, req } from './stage.mjs'

const ENV = { SUPABASE_SECRET_KEY: SECRET, ADMIN_EMAILS: 'admin@example.com' }
const good = {
  business_name: 'Test Mill', contact_name: 'A Tester', email: 'a@example.com', phone: '+2348012345678', country_iso3: 'NGA', sector: 'food_processing',
  employees: 4, years_operating: 5, has_account: 'no', power_sources: ['grid', 'generator'], generator_share: 70, outage_hours_week: 14,
  monthly_fuel_litres: 300, monthly_energy_spend: 270000, currency: 'NGN', finance_need: 'energy_upgrade', amount_requested: 2000000, consent: true,
}

// The same wiring as worker/index.js: public routes first, admin routes only for a signed-in admin
async function app(rf, request, env = ENV) {
  const path = new URL(request.url).pathname
  const pub = path.startsWith('/api/rf/admin/') ? null : await rf.publicRoute(request, env, path)
  if (pub) return pub
  const user = await rf.auth.getUser(request)
  if (!user) return Response.json({ error: 'Please sign in again.' }, { status: 401 })
  if (!rf.auth.isAdmin(user, env)) return Response.json({ error: 'Not allowed' }, { status: 403 })
  return rf.adminRoute(request, env, path, user)
}
const body = async r => r.json()
let n = 0
const ip = () => '10.0.0.' + (++n)

test('status says the form is open only when the tables exist', async () => {
  let fake = installFake(); let rf = await loadRoutes()
  assert.equal((await body(await app(rf, req('GET', '/api/rf/status', { ip: ip() })))).open, true)
  fake.restore()
  fake = installFake({ missingTables: true }); rf = await loadRoutes()
  assert.equal((await body(await app(rf, req('GET', '/api/rf/status', { ip: ip() })))).open, false)
  fake.restore()
  const rf2 = await loadRoutes()
  assert.equal((await body(await app(rf2, req('GET', '/api/rf/status'), {}))).open, false) // no secret key at all
})

test('registration: a good form is saved, screened and answered without scores', async () => {
  const fake = installFake(); const rf = await loadRoutes()
  const res = await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  assert.equal(res.status, 201)
  const out = await body(res)
  assert.match(out.reference, /^RF-[A-Z2-9]{6}$/)
  assert.equal(out.first_idea, 'Solar and battery loan to replace generator power')
  assert.ok(!('priority_score' in out) && !('tier' in out) && !('screening' in out), 'public answer must not carry scores')
  const row = fake.tables.rf_businesses[0]
  assert.equal(row.status, 'screened'); assert.equal(row.tier, 'priority'); assert.equal(row.is_demo, false); assert.equal(row.source, 'form')
  assert.equal(row.consent, true); assert.equal(row.consent_version, 'consent-1'); assert.equal(row.currency, 'NGN')
  assert.equal(row.screening.explanation.length, 15)
  assert.equal(fake.tables.rf_events.length, 2)
  assert.deepEqual(fake.tables.rf_events.map(e => e.kind), ['registered', 'screened'])
  fake.restore()
})

test('registration: bad answers come back as field messages and nothing is saved', async () => {
  const fake = installFake(); const rf = await loadRoutes()
  const res = await app(rf, req('POST', '/api/rf/register', { body: { ...good, email: 'nope', consent: false, sector: 'mining' }, ip: ip() }))
  assert.equal(res.status, 400)
  const out = await body(res)
  assert.ok(out.fields.email && out.fields.consent && out.fields.sector)
  assert.equal(fake.tables.rf_businesses.length, 0)
  fake.restore()
})

test('registration: duplicate, honeypot, size, bad JSON, closed and rate limit', async () => {
  const fake = installFake(); const rf = await loadRoutes()
  const a = ip()
  assert.equal((await app(rf, req('POST', '/api/rf/register', { body: good, ip: a }))).status, 201)
  const dup = await app(rf, req('POST', '/api/rf/register', { body: good, ip: a }))
  assert.equal(dup.status, 409)
  assert.match((await body(dup)).error, /already registered/)
  assert.equal(fake.tables.rf_businesses.length, 1)

  const bot = await app(rf, req('POST', '/api/rf/register', { body: { ...good, business_name: 'Bot Co', botField: 'x' }, ip: ip() }))
  assert.equal(bot.status, 201) // pretends to work
  assert.equal(fake.tables.rf_businesses.length, 1) // but saves nothing

  assert.equal((await app(rf, req('POST', '/api/rf/register', { raw: 'x'.repeat(30000), ip: ip() }))).status, 413)
  assert.equal((await app(rf, req('POST', '/api/rf/register', { raw: '{not json', ip: ip() }))).status, 400)
  assert.equal((await app(rf, req('POST', '/api/rf/register', { raw: '[1,2]', ip: ip() }))).status, 400)

  const spam = ip(); let last
  for (let i = 0; i < 8; i++) last = await app(rf, req('POST', '/api/rf/register', { body: { ...good, email: `s${i}@example.com`, business_name: 'Spam ' + i }, ip: spam }))
  assert.equal(last.status, 429)
  fake.restore()

  const closed = installFake({ missingTables: true }); const rf2 = await loadRoutes()
  const res = await app(rf2, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  assert.equal(res.status, 503)
  closed.restore()
})

test('admin routes need a signed-in admin', async () => {
  const fake = installFake(); const rf = await loadRoutes()
  for (const [m, p] of [['GET', '/api/rf/admin/overview'], ['GET', '/api/rf/admin/businesses'], ['GET', '/api/rf/admin/export'], ['POST', '/api/rf/admin/demo']]) {
    assert.equal((await app(rf, req(m, p, { ip: ip() }))).status, 401, p + ' without a token')
    assert.equal((await app(rf, req(m, p, { token: 'bad', ip: ip() }))).status, 401, p + ' with a bad token')
    assert.equal((await app(rf, req(m, p, { token: 'stranger-token', ip: ip() }))).status, 403, p + ' as someone else')
  }
  assert.equal((await app(rf, req('GET', '/api/rf/admin/overview', { token: 'admin-token', ip: ip() }))).status, 200)
  fake.restore()
})

test('admin: overview, list, detail and the status workflow', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  await app(rf, req('POST', '/api/rf/register', { body: { ...good, business_name: 'Second', email: 'b@example.com', has_account: 'yes', power_sources: ['grid'], generator_share: '' }, ip: ip() }))

  const ov = await body(await app(rf, req('GET', '/api/rf/admin/overview', t)))
  assert.equal(ov.summary.total, 2); assert.equal(ov.summary.with_generator, 1); assert.equal(ov.rules.version, 'rf-rules-1'); assert.equal(ov.rules.rules.length, 15)

  const list = await body(await app(rf, req('GET', '/api/rf/admin/businesses', t)))
  assert.equal(list.rows.length, 2); assert.equal(list.countries.length, 141)
  assert.ok(!('screening' in list.rows[0]), 'the list stays light')

  const id = list.rows.find(r => r.business_name === 'Test Mill').id
  const det = await body(await app(rf, req('GET', '/api/rf/admin/business?id=' + id, t)))
  assert.equal(det.business.screening.explanation.length, 15); assert.equal(det.events.length, 2); assert.equal(det.country.iso3, 'NGA')
  assert.deepEqual(det.next, ['in_review', 'declined', 'closed'])

  assert.equal((await app(rf, req('GET', '/api/rf/admin/business?id=nope', t))).status, 400)
  assert.equal((await app(rf, req('GET', '/api/rf/admin/business?id=00000000-0000-0000-0000-000000000000', t))).status, 404)

  // allowed move, then a move the workflow forbids
  const ok = await app(rf, req('POST', '/api/rf/admin/status', { ...t, body: { id, status: 'in_review', note: 'Called the owner' } }))
  assert.equal(ok.status, 200)
  assert.deepEqual((await body(ok)).next, ['contacted', 'declined', 'closed'])
  const bad = await app(rf, req('POST', '/api/rf/admin/status', { ...t, body: { id, status: 'funded' } }))
  assert.equal(bad.status, 409)
  assert.equal((await app(rf, req('POST', '/api/rf/admin/status', { ...t, body: { id, status: 'approved' } }))).status, 400)
  const ev = fake.tables.rf_events.filter(e => e.business_id === id)
  const move = ev.find(e => e.kind === 'status')
  assert.equal(move.actor, 'admin@example.com'); assert.equal(move.from_status, 'screened'); assert.equal(move.to_status, 'in_review'); assert.equal(move.note, 'Called the owner')

  assert.equal((await app(rf, req('POST', '/api/rf/admin/note', { ...t, body: { id, note: '  ' } }))).status, 400)
  assert.equal((await app(rf, req('POST', '/api/rf/admin/note', { ...t, body: { id, note: 'Asked for last month\'s fuel bills' } }))).status, 200)
  assert.ok(fake.tables.rf_events.some(e => e.kind === 'note' && /fuel bills/.test(e.note)))
  fake.restore()
})

test('admin: re-screening repairs a stale record and is logged', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  const row = fake.tables.rf_businesses[0]
  Object.assign(row, { priority_score: 1, tier: 'low', offer: 'stale', green_score: 0 })
  const res = await app(rf, req('POST', '/api/rf/admin/rescreen', { ...t, body: {} }))
  assert.equal((await body(res)).rescreened, 1)
  assert.equal(row.tier, 'priority'); assert.equal(row.green_score, 100); assert.equal(row.offer, 'Solar and battery loan to replace generator power')
  assert.ok(fake.tables.rf_events.some(e => e.kind === 'rescreened'))
  fake.restore()
})

test('admin: deleting a record removes it and keeps a note with no personal data', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  const id = fake.tables.rf_businesses[0].id
  const res = await app(rf, req('POST', '/api/rf/admin/delete', { ...t, body: { id, reason: 'Owner asked' } }))
  assert.equal(res.status, 200)
  assert.equal(fake.tables.rf_businesses.length, 0)
  const gone = fake.tables.rf_events.find(e => e.kind === 'deleted')
  assert.ok(gone && gone.business_id === null && /Owner asked/.test(gone.note))
  assert.ok(!JSON.stringify(fake.tables.rf_events.find(e => e.kind === 'deleted')).includes('Test Mill'))
  assert.equal((await app(rf, req('POST', '/api/rf/admin/delete', { ...t, body: { id } }))).status, 404)
  fake.restore()
})

test('admin: demo data loads once, clears only itself', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  const load = await body(await app(rf, req('POST', '/api/rf/admin/demo', { ...t, body: { action: 'load' } })))
  assert.equal(load.added, 40)
  assert.equal(fake.tables.rf_businesses.filter(r => r.is_demo).length, 40)
  assert.ok(fake.tables.rf_businesses.filter(r => r.is_demo).every(r => /^DEMO /.test(r.business_name) && /@example\.com$/.test(r.email) && r.source === 'demo' && /^RF-D/.test(r.reference)))
  const again = await body(await app(rf, req('POST', '/api/rf/admin/demo', { ...t, body: { action: 'load' } })))
  assert.equal(again.added, 0, 'loading twice must not double the demo data')
  const clear = await body(await app(rf, req('POST', '/api/rf/admin/demo', { ...t, body: { action: 'clear' } })))
  assert.equal(clear.removed, 40)
  assert.equal(fake.tables.rf_businesses.length, 1)
  assert.equal(fake.tables.rf_businesses[0].business_name, 'Test Mill')
  assert.equal(fake.tables.rf_events.filter(e => e.actor === 'demo data').length, 0)
  assert.equal((await app(rf, req('POST', '/api/rf/admin/demo', { ...t, body: { action: 'boom' } }))).status, 400)
  fake.restore()
})

test('admin: the CSV export is a file and is safe to open in a spreadsheet', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/register', { body: { ...good, business_name: '=cmd|calc', contact_name: '@SUM(1)' }, ip: ip() }))
  const res = await app(rf, req('GET', '/api/rf/admin/export', t))
  assert.match(res.headers.get('content-type'), /text\/csv/)
  assert.match(res.headers.get('content-disposition'), /attachment/)
  const csv = await res.text()
  assert.ok(csv.includes("'=cmd|calc") && csv.includes("'@SUM(1)"))
  assert.ok(!csv.includes(',=cmd'))
  fake.restore()
})

test('hostile text is stored as plain text and never as markup in an API answer', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  const xss = '<img src=x onerror=alert(1)>'
  const res = await app(rf, req('POST', '/api/rf/register', { body: { ...good, business_name: xss + ' Co', contact_name: xss }, ip: ip() }))
  assert.equal(res.status, 201)
  const list = await app(rf, req('GET', '/api/rf/admin/businesses', t))
  assert.match(list.headers.get('content-type'), /application\/json/)
  assert.equal(list.headers.get('cache-control'), 'no-store')
  assert.ok((await body(list)).rows[0].business_name.includes('<img'), 'kept as text: the pages must show it with textContent')
  fake.restore()
})

test('the secret key is required and used only on the server side', async () => {
  const fake = installFake(); const rf = await loadRoutes()
  const res = await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }), { ADMIN_EMAILS: 'admin@example.com' })
  assert.equal(res.status, 503) // no SUPABASE_SECRET_KEY: closed, not a crash
  const sent = fake.calls.filter(c => c.path.startsWith('/rest/'))
  assert.equal(sent.length, 0)
  fake.restore()
})

test('admin: demo records stay out of the live totals and the export unless asked for', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() }))
  await app(rf, req('POST', '/api/rf/admin/demo', { ...t, body: { action: 'load' } }))
  const live = await body(await app(rf, req('GET', '/api/rf/admin/overview', t)))
  assert.equal(live.summary.total, 1); assert.ok(live.demo_count > 0); assert.equal(live.includes_demo, false)
  const all = await body(await app(rf, req('GET', '/api/rf/admin/overview?demo=1', t)))
  assert.equal(all.summary.total, 1 + live.demo_count); assert.equal(all.includes_demo, true)
  const csv = await (await app(rf, req('GET', '/api/rf/admin/export', t))).text()
  assert.equal(csv.trim().split('\n').length, 2)
  const list = await body(await app(rf, req('GET', '/api/rf/admin/businesses', t)))
  assert.ok(list.rows.some(r => r.is_demo))
  fake.restore()
})

test('admin: re-screen all runs a batch at a time and says where to carry on', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  await app(rf, req('POST', '/api/rf/admin/demo', { ...t, body: { action: 'load' } }))
  const total = fake.tables.rf_businesses.length
  assert.ok(total > 20)
  let after = 0, done = 0, calls = 0
  while (after !== null && calls < 10) {
    const r = await body(await app(rf, req('POST', '/api/rf/admin/rescreen', { ...t, body: { after } })))
    assert.ok(r.rescreened <= 20); done += r.rescreened; after = r.next_after; calls++
  }
  assert.equal(done, total); assert.ok(calls >= 2)
  assert.equal(fake.tables.rf_events.filter(e => e.kind === 'rescreened').length, total)
  fake.restore()
})

test('admin: a pilot follow-up is validated, saved, compared with the baseline and shown in the detail and the overview', async () => {
  const fake = installFake(); const rf = await loadRoutes(); const t = { token: 'admin-token' }
  const reg = await body(await app(rf, req('POST', '/api/rf/register', { body: good, ip: ip() })))
  const id = fake.tables.rf_businesses[0].id
  // needs an admin
  assert.equal((await app(rf, req('POST', '/api/rf/admin/followup', { token: 'stranger-token', body: { id, months: 3, fuel: 100 } }))).status, 403)
  assert.equal((await app(rf, req('POST', '/api/rf/admin/followup', { body: { id, months: 3, fuel: 100 } }))).status, 401)
  // bad answers are refused and nothing is saved
  const bad = await app(rf, req('POST', '/api/rf/admin/followup', { ...t, body: { id, months: 0, fuel: -5, outage: 999 } }))
  assert.equal(bad.status, 400); const be = await body(bad); assert.ok(be.errors.months && be.errors.fuel && be.errors.outage)
  assert.equal(fake.tables.rf_followups.length, 0)
  assert.equal((await app(rf, req('POST', '/api/rf/admin/followup', { ...t, body: { id: 'not-an-id', months: 3, fuel: 10 } }))).status, 400)
  assert.equal((await app(rf, req('POST', '/api/rf/admin/followup', { ...t, body: { id: '00000000-0000-4000-8000-000000000000', months: 3, fuel: 10 } }))).status, 404)
  // a good one: baseline in `good` is 300 litres, 270000 spend, 14 outage hours
  const ok = await app(rf, req('POST', '/api/rf/admin/followup', { ...t, body: { id, months: 3, fuel: 120, spend: 140000, outage: 6, adopted: true, verified: true, note: 'Bill checked' } }))
  assert.equal(ok.status, 200); const r = (await body(ok)).followup
  assert.equal(r.result.litres_saved, 180); assert.equal(r.result.litres_pct, 60); assert.equal(r.result.spend_saved, 130000); assert.equal(r.result.verified, true)
  assert.equal(fake.tables.rf_followups.length, 1); assert.equal(fake.tables.rf_followups[0].created_by, 'admin@example.com')
  assert.ok(fake.tables.rf_events.some(e => e.kind === 'followup' && /3 months/.test(e.note)))
  // detail shows it, with the result worked out against the baseline
  const d = await body(await app(rf, req('GET', `/api/rf/admin/business?id=${id}`, t)))
  assert.equal(d.followups.length, 1); assert.equal(d.followups[0].result.litres_saved, 180)
  // overview totals keep checked and reported apart
  const ov = await body(await app(rf, req('GET', '/api/rf/admin/overview', t)))
  assert.equal(ov.pilot.followed_up, 1); assert.equal(ov.pilot.checked, 1); assert.equal(ov.pilot.adopted, 1); assert.equal(ov.pilot.litres_saved_month, 180)
  await app(rf, req('POST', '/api/rf/admin/followup', { ...t, body: { id, months: 6, fuel: 90, adopted: true, verified: false } }))
  const ov2 = await body(await app(rf, req('GET', '/api/rf/admin/overview', t)))
  assert.equal(ov2.pilot.followed_up, 1, 'only the latest follow-up counts for a business'); assert.equal(ov2.pilot.checked, 0); assert.equal(ov2.pilot.litres_saved_month, 210); assert.equal(ov2.pilot.litres_saved_month_checked, 0)
  // deleting the business removes its follow-ups
  await app(rf, req('POST', '/api/rf/admin/delete', { ...t, body: { id } }))
  assert.equal(fake.tables.rf_followups.length, 0)
  fake.restore()
})
