// Run from the submission folder: node --test Backend/Tests/
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { validate, screen, process as run, summarise, toCsv, dedupeKey, nextStates, RULES, GROUP_MAX, WEIGHTS, STATUSES, TRANSITIONS } from '../Source/core.js'
import { demoInputs } from '../Source/demo.js'

const countries = JSON.parse(readFileSync(new URL('../Source/context.json', import.meta.url))).countries
const good = {
  business_name: 'Test Mill', contact_name: 'A Tester', email: 'a@example.com', phone: '+2348012345678', country_iso3: 'NGA', sector: 'food_processing',
  employees: 4, years_operating: 5, has_account: 'no', power_sources: ['grid', 'generator'], generator_share: 70, outage_hours_week: 14,
  monthly_fuel_litres: 300, monthly_energy_spend: 270000, currency: 'ngn', finance_need: 'energy_upgrade', amount_requested: 2000000, consent: true,
}

test('the rule table adds up to 100 points per group and the weights add up to 1', () => {
  for (const g of Object.keys(GROUP_MAX)) assert.equal(RULES.filter(r => r.group === g).reduce((a, r) => a + r.points, 0), 100, g)
  assert.ok(Math.abs(Object.values(WEIGHTS).reduce((a, b) => a + b, 0) - 1) < 1e-9)
})

test('every status has valid next states', () => {
  for (const [s, next] of Object.entries(TRANSITIONS)) { assert.ok(STATUSES[s]); next.forEach(n => assert.ok(STATUSES[n])) }
  assert.deepEqual(nextStates('screened'), ['in_review', 'declined', 'closed'])
  assert.deepEqual(nextStates('nope'), [])
})

test('a good submission is accepted and cleaned', () => {
  const v = validate(good, countries)
  assert.equal(v.ok, true, JSON.stringify(v.errors))
  assert.equal(v.clean.currency, 'NGN')
  assert.equal(v.clean.has_account, false)
  assert.equal(v.clean.country_iso3, 'NGA')
})

test('bad submissions are rejected with plain messages', () => {
  const cases = [
    [{ ...good, business_name: ' ' }, 'business_name'],
    [{ ...good, email: 'nope', phone: '' }, 'email'],
    [{ ...good, email: '', phone: '' }, 'email'],
    [{ ...good, phone: '12' }, 'phone'],
    [{ ...good, country_iso3: 'ZZZ' }, 'country_iso3'],
    [{ ...good, sector: 'mining' }, 'sector'],
    [{ ...good, employees: -1 }, 'employees'],
    [{ ...good, employees: 1.5 }, 'employees'],
    [{ ...good, years_operating: 999 }, 'years_operating'],
    [{ ...good, power_sources: [] }, 'power_sources'],
    [{ ...good, power_sources: ['none', 'grid'] }, 'power_sources'],
    [{ ...good, generator_share: 140 }, 'generator_share'],
    [{ ...good, outage_hours_week: 200 }, 'outage_hours_week'],
    [{ ...good, currency: '' }, 'currency'],
    [{ ...good, finance_need: '' }, 'finance_need'],
    [{ ...good, consent: false }, 'consent'],
    [{ ...good, has_account: undefined }, 'has_account'],
  ]
  for (const [input, field] of cases) { const v = validate(input, countries); assert.equal(v.ok, false, field); assert.ok(v.errors[field], field + ' ' + JSON.stringify(v.errors)) }
  assert.equal(validate(null, countries).ok, false)
  assert.equal(validate('x', countries).ok, false)
})

test('control characters and long text are cleaned, not trusted', () => {
  const v = validate({ ...good, business_name: '  A\u0000B\n\nC' + 'x'.repeat(500) }, countries)
  assert.ok(v.ok)
  assert.ok(v.clean.business_name.length <= 120)
  assert.ok(!/[\u0000-\u001f]/.test(v.clean.business_name))
})

test('a generator-dependent, unbanked firm in a priority country scores high and is offered solar', () => {
  const r = run(good, countries)
  assert.ok(r.ok)
  const s = r.record.screening
  assert.equal(s.offer, 'Solar and battery loan to replace generator power')
  assert.equal(s.scores.green, 30 + 20 + 15 + 15 + 10 + 10)
  assert.equal(r.record.tier, 'priority')
  assert.ok(s.explanation.length === RULES.length)
  assert.equal(s.baseline.annual_energy_spend, 270000 * 12)
  assert.equal(s.baseline.annual_fuel_litres, 3600)
  assert.match(s.note, /not a credit decision/i)
})

test('a firm with an account, on solar, no generator, scores low on green and is not pushed solar loans', () => {
  const r = run({ ...good, has_account: 'yes', power_sources: ['grid', 'solar'], generator_share: '', outage_hours_week: 0, monthly_fuel_litres: '', monthly_energy_spend: '', sector: 'retail_trade', finance_need: 'working_capital', years_operating: 0.5, employees: 0, phone: '', country_iso3: 'XXX' }, countries)
  // A code outside the 141 economies must be rejected rather than guessed
  assert.equal(r.ok, false)
  const ok = run({ ...good, has_account: 'yes', power_sources: ['grid', 'solar'], generator_share: '', outage_hours_week: 0, monthly_fuel_litres: '', monthly_energy_spend: '', sector: 'retail_trade', finance_need: 'working_capital', years_operating: 0.5, employees: 0, phone: '' }, countries)
  assert.ok(ok.ok, JSON.stringify(ok.errors))
  assert.equal(ok.record.screening.offer, 'Open an account first, then review green options')
  assert.ok(ok.record.screening.scores.green <= 10)
  assert.equal(ok.record.tier === 'priority', false)
})

test('missing optional answers lower completeness and raise the needs-info flag', () => {
  const r = run({ ...good, generator_share: '', outage_hours_week: '', monthly_fuel_litres: '', monthly_energy_spend: '', amount_requested: '', phone: '', currency: '' }, countries)
  assert.ok(r.ok, JSON.stringify(r.errors))
  assert.equal(r.record.needs_info, true)
  assert.ok(r.record.completeness < 60)
  assert.ok(r.record.screening.missing.includes('generator_share'))
})

test('unknown firm data for a country does not invent points', () => {
  const ctx = { ...countries.find(c => c.iso3 === 'NGA'), firm_loan: null, firm_survey_year: null }
  const v = validate(good, countries)
  const s = screen(v.clean, ctx)
  const rule = s.explanation.find(e => e.id === 'thin_firm_credit')
  assert.equal(rule.points, 0)
  assert.match(rule.note, /No firm survey/)
})

test('the same input always gives the same result', () => {
  const a = run(good, countries), b = run(good, countries)
  assert.deepEqual(a, b)
})

test('demo data is deterministic, labelled and all passes validation', () => {
  const a = demoInputs(40), b = demoInputs(40)
  assert.deepEqual(a, b)
  assert.equal(a.length, 40)
  const keys = new Set()
  for (const d of a) {
    assert.match(d.business_name, /^DEMO /)
    assert.match(d.email, /@example\.com$/)
    const r = run(d, countries)
    assert.ok(r.ok, d.business_name + JSON.stringify(r.errors))
    keys.add(dedupeKey(r.record))
  }
  assert.equal(keys.size, 40)
})

test('summaries count what they should', () => {
  const rows = demoInputs(40).map(d => ({ ...run(d, countries).record, status: 'screened' }))
  const s = summarise(rows)
  assert.equal(s.total, 40)
  assert.equal(Object.values(s.by_tier).reduce((a, b) => a + b, 0), 40)
  assert.equal(Object.values(s.by_country).reduce((a, b) => a + b, 0), 40)
  assert.equal(s.with_generator, rows.filter(r => r.power_sources.includes('generator')).length)
  assert.equal(summarise([]).total, 0)
})

test('CSV export is safe against spreadsheet formulas and quotes', () => {
  const row = { ...run(good, countries).record, reference: 'RF-1', status: 'screened', created_at: 'x', business_name: '=HYPERLINK("http://x")', contact_name: 'Ann, "A" B' }
  const csv = toCsv([row])
  assert.ok(csv.includes("\"'=HYPERLINK(\"\"http://x\"\")\""), csv.split('\n')[1].slice(0, 200))
  assert.ok(csv.includes('"Ann, ""A"" B"'))
  assert.equal(csv.split('\n')[0].split(',')[0], 'reference')
})

import { pilotResult, EMISSION_KG_PER_LITRE } from '../Source/pilot.js'
test('pilot: litres, money and carbon saved between baseline and follow-up', () => {
  const r = pilotResult({ fuel: 300, spend: 270000, outage: 14 }, { fuel: 120, spend: 140000, outage: 6, verified: true })
  assert.equal(r.complete, true); assert.equal(r.litres_saved, 180); assert.equal(r.litres_pct, 60)
  assert.equal(r.spend_saved, 130000); assert.equal(r.spend_pct, 48); assert.equal(r.outage_change, -8)
  assert.equal(r.co2_kg_month, Math.round(180 * EMISSION_KG_PER_LITRE)); assert.equal(r.co2_kg_year, Math.round(180 * EMISSION_KG_PER_LITRE * 12))
  assert.equal(r.verified, true); assert.match(r.basis, /Checked against a bill/)
})
test('pilot: missing or invalid inputs are not made up, and an increase shows as negative', () => {
  assert.equal(pilotResult({ fuel: 300 }, {}).complete, false)
  assert.equal(pilotResult({ fuel: '', spend: '' }, { fuel: 10 }).complete, false)
  assert.equal(pilotResult({ fuel: -5 }, { fuel: 3 }).complete, false)
  const up = pilotResult({ fuel: 100 }, { fuel: 150 })
  assert.equal(up.litres_saved, -50); assert.equal(up.litres_pct, -50); assert.equal(up.verified, false); assert.match(up.basis, /not checked/)
  assert.equal(pilotResult({ fuel: 0 }, { fuel: 0 }).litres_pct, null)
})

import { validateFollowup, summarisePilot, followupResult } from '../Source/pilot.js'
test('pilot: follow-up answers are validated and cleaned', () => {
  assert.equal(validateFollowup({ months: 3, fuel: 120 }).ok, true)
  const v = validateFollowup({ months: 3, fuel: '120', spend: '', outage: '', adopted: 1, verified: 0, note: '  hi\u0000 there ' })
  assert.equal(v.ok, true); assert.equal(v.value.monthly_fuel_litres, 120); assert.equal(v.value.monthly_energy_spend, null); assert.equal(v.value.adopted_offer, true); assert.equal(v.value.verified, false); assert.equal(v.value.note, 'hi there')
  for (const bad of [{ months: 0, fuel: 1 }, { months: 61, fuel: 1 }, { months: 2.5, fuel: 1 }, { months: 3 }, { months: 3, fuel: -1 }, { months: 3, fuel: 1, outage: 200 }, { months: 3, fuel: 1, spend: -1 }]) assert.equal(validateFollowup(bad).ok, false, JSON.stringify(bad))
})
test('pilot: totals use the latest follow-up per business and keep checked figures apart', () => {
  const biz = [{ id: 'a', monthly_fuel_litres: 300, monthly_energy_spend: 1000, outage_hours_week: 10 }, { id: 'b', monthly_fuel_litres: 100 }, { id: 'c', monthly_fuel_litres: 50 }]
  const f = [
    { business_id: 'a', created_at: '2026-01-01', monthly_fuel_litres: 200, verified: false, adopted_offer: true },
    { business_id: 'a', created_at: '2026-02-01', monthly_fuel_litres: 100, verified: true, adopted_offer: true },
    { business_id: 'b', created_at: '2026-02-01', monthly_fuel_litres: 130, verified: false, adopted_offer: false },
    { business_id: 'gone', created_at: '2026-02-01', monthly_fuel_litres: 1 },
  ]
  const s = summarisePilot(biz, f)
  assert.equal(s.followed_up, 2); assert.equal(s.adopted, 1); assert.equal(s.checked, 1)
  assert.equal(s.litres_saved_month, 170); assert.equal(s.litres_saved_month_checked, 200)
  assert.equal(summarisePilot([], []).followed_up, 0)
  assert.equal(followupResult(biz[0], f[1]).litres_saved, 200)
})
