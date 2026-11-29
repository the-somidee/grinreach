// Real-browser checks of the two pages against the local backend (Backend/Tests/dev-server.mjs).
// Run from the submission folder:  node --test Backend/Tests/browser.test.mjs
// Needs Playwright (npm i playwright). For the accessibility scan also set AXE_PATH to axe-core's axe.min.js.
import test, { before, after } from 'node:test'
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { readFileSync, existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

const require = createRequire(import.meta.url)
const { chromium } = require('playwright')
const here = dirname(fileURLToPath(import.meta.url))
const PORT = 8800 + Math.floor(Math.random() * 90)
const B = `http://localhost:${PORT}/grinreach/`
const AXE = process.env.AXE_PATH && existsSync(process.env.AXE_PATH) ? readFileSync(process.env.AXE_PATH, 'utf8') : null
let server, browser

before(async () => {
  server = spawn('node', [join(here, 'dev-server.mjs'), String(PORT)], { stdio: ['ignore', 'pipe', 'inherit'] })
  await new Promise((ok, no) => { server.stdout.on('data', d => { if (String(d).includes('backend demo')) ok() }); server.on('exit', no); setTimeout(() => no(new Error('server did not start')), 15000) })
  browser = await chromium.launch()
})
after(async () => { await browser?.close(); server?.kill() })

const reset = () => fetch(`http://localhost:${PORT}/__fake/reset`, { method: 'POST' })
const GOOD = { business_name: 'Ade Cassava Mill', contact_name: 'Ade Bello', email: 'ade@example.com', phone: '+2348012345678', country_iso3: 'NGA', sector: 'food_processing', employees: 6, years_operating: 4.5, has_account: 'no', power_sources: ['grid', 'generator'], generator_share: 70, outage_hours_week: 14, monthly_fuel_litres: 300, monthly_energy_spend: 270000, currency: 'NGN', finance_need: 'energy_upgrade', amount_requested: 2000000, consent: true }
const seed = async (o = {}) => { const r = await fetch(`http://localhost:${PORT}/api/rf/register`, { method: 'POST', headers: { 'content-type': 'application/json', 'cf-connecting-ip': '9.9.9.' + Math.floor(Math.random() * 250) }, body: JSON.stringify({ ...GOOD, ...o }) }); assert.equal(r.status, 201) }
const tables = async () => (await fetch(`http://localhost:${PORT}/__fake/tables`)).json()
async function page(w = 1280, h = 900, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, acceptDownloads: true, ...opts })
  const p = await ctx.newPage(); p.errors = []
  p.on('pageerror', e => p.errors.push(e.message))
  p.on('console', m => { if (m.type() === 'error' && !/fonts\.|ERR_TUNNEL|favicon/.test(m.text())) p.errors.push(m.text()) })
  p.on('dialog', d => d.accept())
  return p
}
async function axe(p, label) {
  if (!AXE) return
  await p.addScriptTag({ content: AXE })
  const v = await p.evaluate(async () => (await axe.run(document, { resultTypes: ['violations'] })).violations.map(x => `${x.impact}: ${x.id} (${x.nodes.length}) ${x.nodes[0].target.join(' ')}`))
  assert.deepEqual(v, [], `accessibility problems on ${label}`)
}
const noOverflow = async p => assert.equal(await p.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, 'sideways scroll')

async function fillRegister(p, o = {}) {
  const d = { name: 'Ade Cassava Mill', email: 'ade@example.com', ...o }
  await p.fill('#business_name', d.name); await p.fill('#contact_name', 'Ade Bello'); await p.fill('#email', d.email); await p.fill('#phone', '+234 801 234 5678')
  await p.selectOption('#country_iso3', 'NGA'); await p.check('input[name=sector][value=food_processing]'); await p.fill('#employees', '6'); await p.fill('#years_operating', '4.5')
  await p.click('#next')
  await p.check('input[name=power_sources][value=grid]'); await p.check('input[name=power_sources][value=generator]')
  await p.fill('#generator_share', '70'); await p.fill('#outage_hours_week', '14'); await p.fill('#monthly_fuel_litres', '300'); await p.fill('#monthly_energy_spend', '270000'); await p.fill('#currency', 'ngn')
  await p.click('#next')
  await p.check('input[name=has_account][value=no]'); await p.check('input[name=finance_need][value=energy_upgrade]'); await p.fill('#amount_requested', '2000000'); await p.check('#consent')
}

test('register (live): validation, steps, saving, duplicates', async () => {
  await reset()
  const p = await page()
  await p.goto(B + 'register/', { waitUntil: 'networkidle' })
  assert.equal(await p.locator('#mode').isHidden(), true, 'no demo banner when the server is open')
  assert.equal(await p.locator('#done').isHidden(), true, 'the thank-you box stays hidden')
  await axe(p, 'register step 1')
  await p.click('#next')
  assert.equal(await p.evaluate(() => document.activeElement.id), 'business_name', 'focus goes to the first problem')
  assert.ok((await p.textContent('#err-business_name')).length > 0)
  await p.fill('#business_name', 'Zed'); assert.equal(await p.textContent('#err-business_name'), '', 'an error clears when the answer is fixed')
  await p.fill('#business_name', ''); await p.click('#next')

  await fillRegister(p)
  await p.click('#next'); await p.waitForSelector('#done:not([hidden])')
  assert.match(await p.textContent('#ref'), /^RF-[A-Z2-9]{6}$/)
  assert.equal(await p.textContent('#idea'), 'Solar and battery loan to replace generator power')
  assert.doesNotMatch(await p.evaluate(() => document.getElementById('done').innerText), /score|tier|priority/i, 'applicants never see scores')
  await axe(p, 'register success')
  const rows = (await tables()).rf_businesses
  assert.equal(rows.length, 1); assert.equal(rows[0].phone, '+2348012345678'); assert.equal(rows[0].currency, 'NGN'); assert.equal(rows[0].tier, 'priority')
  assert.deepEqual((await tables()).rf_events.map(e => e.kind), ['registered', 'screened'])
  assert.deepEqual(p.errors, [])

  await p.click('#again'); await fillRegister(p); await p.click('#next')
  await p.waitForFunction(() => document.getElementById('err-form').textContent.length > 0)
  assert.match(await p.textContent('#err-form'), /already registered/)
  assert.equal((await tables()).rf_businesses.length, 1)
  await p.context().close()
})

test('register on a phone: no sideways scroll at any step, big tap targets', async () => {
  await reset()
  const p = await page(390, 844)
  await p.goto(B + 'register/', { waitUntil: 'networkidle' }); await noOverflow(p)
  const small = await p.evaluate(() => [...document.querySelectorAll('.choice span, .btn, input[type=text], input[type=email], select')].filter(e => !e.closest('.hp') && e.offsetParent && e.getBoundingClientRect().height < 44).length)
  assert.equal(small, 0, 'every control is at least 44px tall')
  await fillRegister(p, { name: 'Phone Mill', email: 'phone@example.com' }); await noOverflow(p)
  await p.click('#next'); await p.waitForSelector('#done:not([hidden])'); await noOverflow(p)
  await p.context().close()
})

test('register (demo): works without a server and feeds the admin demo', async () => {
  await reset()
  const p = await page()
  await p.route('**/api/rf/**', r => r.abort())
  await p.goto(B + 'register/?demo=1', { waitUntil: 'networkidle' })
  assert.match(await p.textContent('#mode'), /Demo mode/)
  const before = (await tables()).rf_businesses.length
  await fillRegister(p, { name: 'My Test Bakery', email: 'bakery@example.com' })
  await p.click('#next'); await p.waitForSelector('#done:not([hidden])')
  assert.match(await p.textContent('#done-kicker'), /Demo/)
  assert.equal((await tables()).rf_businesses.length, before, 'nothing was sent to the server')
  assert.equal(await p.locator('#seeadmin').isVisible(), true)
  await p.goto(B + 'admin/?demo=1#businesses', { waitUntil: 'networkidle' })
  await p.fill('#bq', 'My Test Bakery'); await p.waitForTimeout(150)
  assert.equal(await p.locator('.rowitem:not(.listhead)').count(), 1, 'the test business appears in the demo admin')
  await p.locator('.rowitem:not(.listhead)').click()
  assert.match(await p.textContent('#sheet'), /Why this score/)
  assert.match(await p.textContent('#sheet'), /Solar and battery loan/)
  await p.context().close()
})

test('admin: signed-out visitors see the gate, wrong passwords fail, non-admins are refused', async () => {
  await reset(); await seed()
  const p = await page()
  await p.goto(B + 'admin/', { waitUntil: 'networkidle' })
  assert.equal(await p.locator('#gate').isVisible(), true); assert.equal(await p.locator('#app').isHidden(), true)
  assert.equal(await p.locator('#tabs').isHidden(), true, 'no admin tabs before sign-in')
  await axe(p, 'admin gate')
  await p.fill('#email', 'admin@example.com'); await p.fill('#pw', 'wrong'); await p.click('#login-btn')
  await p.waitForFunction(() => document.getElementById('login-err').textContent.length > 0)
  assert.match(await p.textContent('#login-err'), /did not work/)
  assert.equal(await p.locator('#app').isHidden(), true)

  // a signed-in person who is not on the admin list gets nothing
  await p.fill('#email', 'stranger@example.com'); await p.fill('#pw', 'pw'); await p.click('#login-btn')
  await p.waitForSelector('#app:not([hidden])'); await p.waitForTimeout(400)
  assert.match(await p.textContent('#app'), /Not allowed/)
  assert.doesNotMatch(await p.textContent('#app'), /Ade Cassava/)
  await p.context().close()
})

test('admin (live): load demo data, filter, review a business, move it, note it, export, delete', async () => {
  await reset(); await seed()
  const p = await page()
  await p.goto(B + 'admin/', { waitUntil: 'networkidle' })
  await p.fill('#email', 'admin@example.com'); await p.fill('#pw', 'correct horse'); await p.click('#login-btn')
  await p.waitForSelector('#app:not([hidden])')
  assert.match(await p.textContent('#who'), /Live/)
  await p.waitForSelector('.tile')
  assert.match(await p.textContent('.tile .v'), /^1$/, 'the one real registration from the earlier test')
  await axe(p, 'admin overview')

  await p.click('[data-v=businesses]'); await p.waitForSelector('.rowitem:not(.listhead)')
  await p.click('text=Load demo data'); await p.waitForFunction(() => /41 of 41/.test(document.getElementById('bcount').textContent))
  assert.equal((await tables()).rf_businesses.filter(r => r.is_demo).length, 40)
  await axe(p, 'admin businesses')

  await p.selectOption('#ft', 'priority'); await p.waitForTimeout(120)
  const priorityCount = await p.locator('.rowitem:not(.listhead)').count()
  assert.ok(priorityCount > 0 && priorityCount < 41)
  assert.equal((await p.locator('.rowitem:not(.listhead) .c3 .chip').allTextContents()).every(t => t === 'Priority'), true)
  await p.selectOption('#ft', ''); await p.fill('#bq', 'Ade Cassava'); await p.waitForTimeout(120)
  assert.equal(await p.locator('.rowitem:not(.listhead)').count(), 1)
  await p.locator('.rowitem:not(.listhead)').click()
  await p.waitForSelector('#dr-title')
  const sheet = await p.textContent('#sheet')
  assert.match(sheet, /Ade Cassava Mill/); assert.match(sheet, /Runs a generator/); assert.match(sheet, /\+30 of 30/); assert.match(sheet, /3,600 a year/)
  await axe(p, 'business panel')

  // the workflow only offers legal next stages
  assert.equal(await p.locator('#sheet button:has-text("Move to Funded")').count(), 0)
  await p.fill('#dr-note', 'Called the owner, wants solar'); await p.click('#sheet button:has-text("Move to In review")')
  await p.waitForFunction(() => /Moved from Screened to In review/.test(document.getElementById('sheet').textContent))
  assert.match(await p.textContent('#sheet'), /Called the owner, wants solar/)
  await p.click('#sheet button:has-text("Move to Contacted")'); await p.waitForFunction(() => /Moved from In review to Contacted/.test(document.getElementById('sheet').textContent))
  await p.fill('#dr-note', 'Asked for last month\'s fuel bills'); await p.click('#sheet button:has-text("Add note only")')
  await p.waitForFunction(() => /fuel bills/.test(document.getElementById('sheet').textContent))
  const row = (await tables()).rf_businesses.find(r => r.business_name === 'Ade Cassava Mill')
  assert.equal(row.status, 'contacted')
  assert.ok((await tables()).rf_events.filter(e => e.business_id === row.id).some(e => e.actor === 'admin@example.com' && e.kind === 'status'))

  // export is a real CSV download
  await p.keyboard.press('Escape'); await p.fill('#bq', '')
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('text=Export CSV')])
  assert.equal(dl.suggestedFilename(), 'GrinReach Businesses.csv')
  const csv = readFileSync(await dl.path(), 'utf8')
  assert.equal(csv.split('\n').length, 2, 'export leaves out the 40 demo records'); assert.match(csv.split('\n')[0], /^reference,created_at,status,tier/)

  // delete one record: it goes, and a note without personal details stays
  await p.fill('#bq', 'Ade Cassava'); await p.waitForTimeout(120); await p.locator('.rowitem:not(.listhead)').click()
  await p.waitForSelector('#sheet button:has-text("Delete this business")'); await p.click('#sheet button:has-text("Delete this business")')
  await p.waitForFunction(() => document.getElementById('drawer').hidden)
  const after = await tables()
  assert.equal(after.rf_businesses.some(r => r.business_name === 'Ade Cassava Mill'), false)
  const gone = after.rf_events.find(e => e.kind === 'deleted'); assert.ok(gone && gone.business_id === null && !/Ade/.test(gone.note))

  // clear only the demo records
  await p.fill('#bq', ''); await p.click('text=Clear demo data'); await p.waitForFunction(() => /0 of 0/.test(document.getElementById('bcount').textContent))
  assert.equal((await tables()).rf_businesses.length, 0)
  for (const v of ['how', 'rules']) { await p.click(`[data-v=${v}]`); await p.waitForTimeout(300); await axe(p, 'admin ' + v) }
  assert.match(await p.textContent('#app'), /Scoring rules/)
  assert.deepEqual(p.errors, [])
  await p.context().close()
})

test('admin (live): text from the form can never run as script', async () => {
  await reset()
  const p = await page()
  await p.goto(B + 'register/', { waitUntil: 'networkidle' })
  await fillRegister(p, { name: '<img src=x onerror="window.__pwned=1">Evil Co', email: 'evil@example.com' })
  await p.click('#next'); await p.waitForSelector('#done:not([hidden])')
  await p.goto(B + 'admin/', { waitUntil: 'networkidle' })
  await p.fill('#email', 'admin@example.com'); await p.fill('#pw', 'correct horse'); await p.click('#login-btn')
  await p.click('[data-v=businesses]'); await p.waitForSelector('.rowitem:not(.listhead)')
  assert.match(await p.textContent('#blist'), /<img src=x/, 'shown as plain text')
  await p.locator('.rowitem:not(.listhead)').first().click(); await p.waitForSelector('#dr-title')
  assert.equal(await p.evaluate(() => window.__pwned), undefined)
  assert.equal(await p.locator('#sheet img').count(), 0)
  await p.context().close()
})

test('admin (demo): works with no sign-in, workflow and reset behave', async () => {
  const p = await page()
  await p.route('**/api/rf/**', r => r.abort()) // prove it never needs the server
  await p.goto(B + 'admin/?demo=1', { waitUntil: 'networkidle' })
  assert.match(await p.textContent('#who'), /Demo data/)
  await p.waitForSelector('.tile'); assert.equal((await p.locator('.tile .v').first().textContent()), '40')
  await axe(p, 'admin demo overview')
  await p.click('[data-v=businesses]'); await p.waitForSelector('.rowitem:not(.listhead)')
  assert.equal(await p.locator('.rowitem:not(.listhead)').count(), 40)
  await p.selectOption('#fs', 'funded'); await p.waitForTimeout(120)
  assert.ok(await p.locator('.rowitem:not(.listhead)').count() > 0)
  await p.selectOption('#fs', 'screened'); await p.waitForTimeout(120)
  await p.locator('.rowitem:not(.listhead)').first().click(); await p.waitForSelector('#dr-title')
  const name = await p.textContent('#dr-title'); assert.match(name, /^DEMO /)
  await p.click('#sheet button:has-text("Move to In review")'); await p.waitForFunction(() => /Moved from Screened to In review/.test(document.getElementById('sheet').textContent))
  await p.keyboard.press('Escape')
  await p.reload({ waitUntil: 'networkidle' }); await p.click('[data-v=businesses]'); await p.selectOption('#fs', 'in_review'); await p.fill('#bq', name); await p.waitForTimeout(150)
  assert.equal(await p.locator('.rowitem:not(.listhead)').count(), 1, 'the change survives a reload')
  await p.fill('#bq', ''); await p.click('text=Reset the demo'); await p.waitForTimeout(200); await p.selectOption('#fs', ''); await p.fill('#bq', name); await p.waitForTimeout(150)
  await p.selectOption('#fs', 'screened'); assert.equal(await p.locator('.rowitem:not(.listhead)').count() > 0, true)
  assert.deepEqual(p.errors, [])
  await p.context().close()
})

test('admin on a phone: no sideways scroll, panel usable', async () => {
  const p = await page(390, 844)
  await p.goto(B + 'admin/?demo=1', { waitUntil: 'networkidle' }); await noOverflow(p)
  for (const v of ['businesses', 'how', 'rules', 'overview']) { await p.click(`[data-v=${v}]`); await p.waitForTimeout(250); await noOverflow(p) }
  await p.click('[data-v=businesses]'); await p.locator('.rowitem:not(.listhead)').first().click(); await p.waitForSelector('#dr-title')
  assert.equal(await p.evaluate(() => { const s = document.getElementById('sheet'); return s.scrollWidth > s.clientWidth }), false)
  assert.equal(await p.locator('#sheet >> text=Close').first().isVisible(), true)
  await p.context().close()
})
