// GrinReach core: how a registered business is checked, enriched, screened and matched.
// No dependencies. The same file runs in the Worker (the real system) and in the browser (the demo),
// so what a judge sees in the demo is exactly what the server does.
//
// What this is: a transparent screening aid for a fintech's green lending desk.
// What it is not: a credit score or a loan decision. Weights and thresholds below are STARTING RULES set by
// the author, not validated against repayment data. A pilot should calibrate them (see README).

export const RULES_VERSION = 'rf-rules-1'
export const CONSENT_VERSION = 'consent-1'

export const SECTORS = {
  farming: 'Farming',
  food_processing: 'Food processing',
  retail_trade: 'Retail and trade',
  manufacturing: 'Manufacturing',
  services: 'Services',
  other: 'Other',
}
export const NEEDS = {
  energy_upgrade: 'Cleaner or cheaper power',
  farm_inputs: 'Farm inputs and water tools',
  equipment: 'Equipment',
  working_capital: 'Working capital',
  none: 'Nothing right now',
}
export const POWER = { grid: 'Grid electricity', generator: 'Generator', solar: 'Solar', other: 'Other', none: 'No power' }
export const STATUSES = {
  screened: 'Screened',
  in_review: 'In review',
  contacted: 'Contacted',
  offer_made: 'Offer made',
  funded: 'Funded',
  declined: 'Declined',
  closed: 'Closed',
}
// Which stage a business can move to next
export const TRANSITIONS = {
  screened: ['in_review', 'declined', 'closed'],
  in_review: ['contacted', 'declined', 'closed'],
  contacted: ['offer_made', 'declined', 'closed'],
  offer_made: ['funded', 'declined', 'closed'],
  funded: ['closed'],
  declined: ['in_review'],
  closed: ['in_review'],
}
export const nextStates = status => TRANSITIONS[status] || []

// ---- the scoring rules: each rule is points out of its group's 100 ----------
// Three views of the same business, each 0 to 100:
//   green     does the business use resources in a way a green offer could improve?
//   access    is it left out of formal finance, in a country where that is common?
//   readiness could it take on finance now (age, size, contact, a stated need)?
export const WEIGHTS = { green: 0.4, access: 0.3, readiness: 0.3 }
export const TIERS = { priority: 60, standard: 35 } // priority score at or above these
export const MIN_COMPLETENESS = 60 // below this, the record is flagged "needs info"
export const THRESHOLDS = { generatorShare: 50, outagesHigh: 10, outagesSome: 5, exclusionAccountShare: 75, thinFirmCredit: 25, yearsSome: 1, yearsEstablished: 3 }

export const RULES = [
  { group: 'green', id: 'uses_generator', label: 'Runs a generator', points: 30 },
  { group: 'green', id: 'generator_majority', label: 'Generator gives half or more of its power', points: 20 },
  { group: 'green', id: 'outages', label: 'Frequent power cuts', points: 15, note: '15 points at 10 or more hours a week, 8 points at 5 or more' },
  { group: 'green', id: 'buys_fuel', label: 'Spends on fuel every month', points: 15 },
  { group: 'green', id: 'resource_sector', label: 'Farming or food processing', points: 10 },
  { group: 'green', id: 'not_on_solar', label: 'Not already on solar', points: 10 },
  { group: 'access', id: 'no_account', label: 'No account at a bank or on a phone', points: 40 },
  { group: 'access', id: 'country_exclusion', label: 'Country where under 75 in 100 adults have an account', points: 20 },
  { group: 'access', id: 'country_priority', label: 'Country on the priority list (confirmed adds a second step)', points: 20, note: '10 points if priority, 10 more if confirmed below what the model expects' },
  { group: 'access', id: 'thin_firm_credit', label: 'Country where under 25 in 100 firms have a bank loan', points: 20 },
  { group: 'readiness', id: 'years', label: 'Has been operating', points: 50, note: '25 points at 1 year or more, 50 at 3 years or more' },
  { group: 'readiness', id: 'has_staff', label: 'Has at least one worker besides the owner', points: 15 },
  { group: 'readiness', id: 'contactable', label: 'Can be reached', points: 10, note: '10 points with email and phone, 5 with one' },
  { group: 'readiness', id: 'amount_stated', label: 'Has said how much it needs', points: 15 },
  { group: 'readiness', id: 'need_stated', label: 'Has a stated need for finance', points: 10 },
]
export const GROUP_MAX = { green: 100, access: 100, readiness: 100 }

// ---- cleaning and validation -------------------------------------------------
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const text = (v, max) => String(v ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max)
const isBlank = v => v === undefined || v === null || String(v).trim() === ''
const toBool = v => v === true || ['yes', 'true', 'on', '1', 'y'].includes(String(v).toLowerCase())
const toNum = v => (isBlank(v) ? null : Number(String(v).replace(/,/g, '')))

// Checks a form submission. Returns { ok, errors: { field: message }, clean }.
// `countries` is the list from context.json. Nothing here trusts the browser.
export function validate(input, countries) {
  const f = input && typeof input === 'object' ? input : {}
  const errors = {}
  const clean = {}
  const need = (field, msg) => { errors[field] = msg }

  clean.business_name = text(f.business_name, 120)
  if (clean.business_name.length < 2) need('business_name', 'Please tell us the name of the business.')
  clean.contact_name = text(f.contact_name, 120)
  if (clean.contact_name.length < 2) need('contact_name', 'Please tell us your name.')

  const email = text(f.email, 254).toLowerCase()
  const phone = text(f.phone, 40).replace(/[^\d+]/g, '')
  clean.email = email || null
  clean.phone = phone || null
  if (email && !EMAIL.test(email)) need('email', 'That email does not look right.')
  if (phone && !/^\+?\d{7,15}$/.test(phone)) need('phone', 'Phone numbers have 7 to 15 digits.')
  if (!email && !phone) need('email', 'Please give an email or a phone number so we can reach you.')

  const c = countries.find(x => x.iso3 === String(f.country_iso3 || '').toUpperCase())
  if (!c) need('country_iso3', 'Please choose the country.')
  clean.country_iso3 = c ? c.iso3 : null

  clean.sector = String(f.sector || '')
  if (!SECTORS[clean.sector]) need('sector', 'Please choose what the business does.')

  const range = (field, label, min, max, { integer = false, required = false } = {}) => {
    const n = toNum(f[field])
    if (n === null) { if (required) need(field, `Please fill in ${label}.`); clean[field] = null; return }
    if (!Number.isFinite(n) || n < min || n > max || (integer && !Number.isInteger(n))) { need(field, `${label[0].toUpperCase() + label.slice(1)} must be ${integer ? 'a whole number ' : 'a number '}from ${min} to ${max}.`); clean[field] = null; return }
    clean[field] = integer ? n : Math.round(n * 10) / 10
  }
  range('employees', 'the number of people working there', 0, 500, { integer: true, required: true })
  range('years_operating', 'how many years it has operated', 0, 80, { required: true })

  if (isBlank(f.has_account)) need('has_account', 'Please say whether you have an account.')
  clean.has_account = toBool(f.has_account)

  const srcs = (Array.isArray(f.power_sources) ? f.power_sources : isBlank(f.power_sources) ? [] : [f.power_sources]).map(String)
  clean.power_sources = [...new Set(srcs.filter(s => POWER[s]))]
  if (!clean.power_sources.length) need('power_sources', 'Please choose at least one way the business gets power.')
  if (clean.power_sources.includes('none') && clean.power_sources.length > 1) need('power_sources', '"No power" cannot go with other choices.')
  const gen = clean.power_sources.includes('generator')

  range('generator_share', 'the share of power from the generator', 0, 100, { integer: true })
  if (!gen) clean.generator_share = null
  range('outage_hours_week', 'hours without power in a week', 0, 168)
  range('monthly_fuel_litres', 'litres of fuel a month', 0, 1000000)
  range('monthly_energy_spend', 'monthly spend on fuel and power', 0, 1e12)
  const cur = text(f.currency, 3).toUpperCase()
  if (clean.monthly_energy_spend !== null || !isBlank(f.amount_requested)) {
    if (!/^[A-Z]{3}$/.test(cur)) need('currency', 'Please give the currency as three letters, for example NGN.')
  }
  clean.currency = /^[A-Z]{3}$/.test(cur) ? cur : null

  clean.finance_need = String(f.finance_need || '')
  if (!NEEDS[clean.finance_need]) need('finance_need', 'Please choose what finance you would use.')
  range('amount_requested', 'the amount you need', 0, 1e12)

  if (!toBool(f.consent)) need('consent', 'We can only save your details if you agree.')
  clean.consent = toBool(f.consent)

  return { ok: Object.keys(errors).length === 0, errors, clean }
}

// ---- screening --------------------------------------------------------------
const OFFERS = {
  solar: 'Solar and battery loan to replace generator power',
  backup: 'Loan for clean backup power and energy-saving machines',
  farm: 'Credit for climate-smart inputs and water-saving tools, repaid at harvest',
  equipment: 'Loan for energy-saving equipment',
  account: 'Open an account first, then review green options',
}

// Turns a clean record plus its country's row into scores, a tier, an offer and the reasons.
export function screen(b, ctx) {
  const T = THRESHOLDS
  const gen = b.power_sources.includes('generator')
  const solar = b.power_sources.includes('solar')
  const buysFuel = (b.monthly_fuel_litres ?? 0) > 0 || (b.monthly_energy_spend ?? 0) > 0
  const resource = b.sector === 'farming' || b.sector === 'food_processing'
  const out = b.outage_hours_week ?? 0
  const missing = []
  if (gen && b.generator_share === null) missing.push('generator_share')
  if (b.outage_hours_week === null) missing.push('outage_hours_week')
  if (b.monthly_fuel_litres === null && b.monthly_energy_spend === null) missing.push('monthly_fuel_litres')
  if (b.amount_requested === null) missing.push('amount_requested')
  if (!b.phone) missing.push('phone')
  const applicable = 4 + (gen ? 1 : 0) + 0 // outage, fuel or spend, amount, phone, (generator share)
  const completeness = Math.round(((applicable - missing.length) / applicable) * 100)

  const hit = {}
  const pts = {}
  const set = (id, points, note) => { pts[id] = points; hit[id] = { points, note } }
  // green
  set('uses_generator', gen ? 30 : 0, gen ? 'Reports a generator' : 'No generator reported')
  set('generator_majority', gen && b.generator_share !== null && b.generator_share >= T.generatorShare ? 20 : 0,
    !gen ? 'No generator' : b.generator_share === null ? 'Share of power from the generator not answered' : `Generator gives ${b.generator_share} in 100 of its power`)
  set('outages', out >= T.outagesHigh ? 15 : out >= T.outagesSome ? 8 : 0,
    b.outage_hours_week === null ? 'Power cuts not answered' : `${out} hours a week without power`)
  set('buys_fuel', buysFuel ? 15 : 0, buysFuel ? 'Spends on fuel or power each month' : 'No monthly fuel spend reported')
  set('resource_sector', resource ? 10 : 0, SECTORS[b.sector])
  set('not_on_solar', solar ? 0 : 10, solar ? 'Already uses solar' : 'Not on solar yet')
  // access
  set('no_account', b.has_account ? 0 : 40, b.has_account ? 'Has an account' : 'No account')
  set('country_exclusion', ctx.account !== null && ctx.account < T.exclusionAccountShare ? 20 : 0, `${Math.round(ctx.account)} in 100 adults in ${ctx.short} have an account`)
  set('country_priority', (ctx.priority ? 10 : 0) + (ctx.confident_below ? 10 : 0), ctx.confident_below ? 'Confirmed priority country' : ctx.priority ? 'Priority watch-list country' : 'Not a priority country')
  const loan = ctx.firm_loan
  set('thin_firm_credit', loan !== null && loan !== undefined && loan < T.thinFirmCredit ? 20 : 0,
    loan === null || loan === undefined ? 'No firm survey for this country' : `${Math.round(loan)} in 100 firms in ${ctx.short} have a bank loan (survey ${ctx.firm_survey_year})`)
  // readiness
  const yrs = b.years_operating
  set('years', yrs >= T.yearsEstablished ? 50 : yrs >= T.yearsSome ? 25 : 0, `${yrs} years operating`)
  set('has_staff', b.employees >= 1 ? 15 : 0, `${b.employees} people working`)
  set('contactable', b.email && b.phone ? 10 : 5, b.email && b.phone ? 'Email and phone' : 'One way to reach them')
  set('amount_stated', b.amount_requested !== null ? 15 : 0, b.amount_requested !== null ? 'Amount given' : 'Amount not given')
  set('need_stated', b.finance_need !== 'none' ? 10 : 0, NEEDS[b.finance_need])

  const explanation = RULES.map(r => ({ group: r.group, id: r.id, label: r.label, max: r.points, points: pts[r.id], note: hit[r.id].note }))
  const total = g => explanation.filter(e => e.group === g).reduce((a, e) => a + e.points, 0)
  const scores = { green: total('green'), access: total('access'), readiness: total('readiness') }
  const priority = Math.round(WEIGHTS.green * scores.green + WEIGHTS.access * scores.access + WEIGHTS.readiness * scores.readiness)
  const tier = priority >= TIERS.priority ? 'priority' : priority >= TIERS.standard ? 'standard' : 'low'

  // offer matching: plain rules, first match wins
  let offer, why
  if (b.finance_need === 'energy_upgrade' || (gen && (b.generator_share >= T.generatorShare || out >= T.outagesHigh))) {
    offer = OFFERS.solar; why = 'Runs on a generator or asks for cleaner power'
  } else if (resource || b.finance_need === 'farm_inputs') {
    offer = OFFERS.farm; why = 'Farming or food business, or asks for farm inputs'
  } else if (gen) {
    offer = OFFERS.backup; why = 'Uses a generator'
  } else if (b.finance_need === 'equipment') {
    offer = OFFERS.equipment; why = 'Asks for equipment'
  } else {
    offer = OFFERS.account; why = 'No clear resource-saving need yet'
  }
  const annual = b.monthly_energy_spend !== null ? Math.round(b.monthly_energy_spend * 12) : null
  return {
    rules_version: RULES_VERSION,
    scores, priority_score: priority, tier,
    needs_info: completeness < MIN_COMPLETENESS, completeness, missing,
    offer, offer_why: why,
    country_offer: ctx.firm_offer || ctx.household_offer || null,
    country: { short: ctx.short, account: ctx.account, readiness_group: ctx.readiness_group, quadrant: ctx.quadrant, firm_group: ctx.firm_group },
    baseline: {
      monthly_fuel_litres: b.monthly_fuel_litres, annual_fuel_litres: b.monthly_fuel_litres !== null ? Math.round(b.monthly_fuel_litres * 12) : null,
      annual_energy_spend: annual, currency: b.currency,
    },
    explanation,
    note: 'Screening aid only. Not a credit decision: a lender must run its own checks.',
  }
}

// One call from raw form data to a record ready to save. Returns { ok:false, errors } or { ok:true, record }.
export function process(input, countries) {
  const v = validate(input, countries)
  if (!v.ok) return { ok: false, errors: v.errors }
  const ctx = countries.find(c => c.iso3 === v.clean.country_iso3)
  const s = screen(v.clean, ctx)
  return { ok: true, record: { ...v.clean, screening: s, green_score: s.scores.green, access_score: s.scores.access, readiness_score: s.scores.readiness,
    priority_score: s.priority_score, tier: s.tier, needs_info: s.needs_info, completeness: s.completeness, offer: s.offer, rules_version: RULES_VERSION } }
}

export const dedupeKey = b => `${(b.email || b.phone || '').toLowerCase()}|${b.business_name.toLowerCase()}`

// ---- summaries for the admin overview ---------------------------------------
export function summarise(rows) {
  const count = (key, f = r => r[key]) => { const m = {}; rows.forEach(r => { const k = f(r); if (k !== null && k !== undefined) m[k] = (m[k] || 0) + 1 }); return m }
  const gen = rows.filter(r => (r.power_sources || []).includes('generator'))
  const sumLitres = rows.reduce((a, r) => a + (Number(r.monthly_fuel_litres) || 0), 0)
  const withFuel = rows.filter(r => r.monthly_fuel_litres !== null && r.monthly_fuel_litres !== undefined).length
  const avg = k => rows.length ? Math.round(rows.reduce((a, r) => a + (Number(r[k]) || 0), 0) / rows.length) : 0
  return {
    total: rows.length,
    by_status: count('status'), by_tier: count('tier'), by_country: count('country_iso3'), by_offer: count('offer'), by_sector: count('sector'),
    with_generator: gen.length,
    no_account: rows.filter(r => !r.has_account).length,
    needs_info: rows.filter(r => r.needs_info).length,
    priority: rows.filter(r => r.tier === 'priority').length,
    baseline_monthly_litres: Math.round(sumLitres), baseline_reporting: withFuel,
    avg_priority: avg('priority_score'), avg_completeness: avg('completeness'),
    funded: rows.filter(r => r.status === 'funded').length,
  }
}

// CSV for the admin export. Cells that start with = + - @ are prefixed so a spreadsheet will not run them.
const COLS = ['reference', 'created_at', 'status', 'tier', 'priority_score', 'green_score', 'access_score', 'readiness_score', 'business_name', 'contact_name', 'email', 'phone', 'country_iso3', 'sector', 'employees', 'years_operating', 'has_account', 'power_sources', 'generator_share', 'outage_hours_week', 'monthly_fuel_litres', 'monthly_energy_spend', 'currency', 'finance_need', 'amount_requested', 'offer', 'completeness', 'needs_info', 'is_demo']
export function toCsv(rows) {
  const cell = v => {
    let s = Array.isArray(v) ? v.join('; ') : v === null || v === undefined ? '' : String(v)
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s
  }
  return [COLS.join(','), ...rows.map(r => COLS.map(c => cell(r[c])).join(','))].join('\n')
}
