// The pilot calculation: what changed between the fuel use a business reported at registration (the baseline)
// and what it reports after a resource-saving offer (the follow-up). All figures are per month.
// One small pure function, used by the story page lab, the operations desk and the Worker, so they always agree.
//
// Carbon: litres of fuel saved times a published emission factor for diesel. About 2.68 kg of CO2 per litre is a commonly
// cited figure; it must be cited from its source and confirmed for the fuel in use before any result is reported.
// The estimate is only as good as the litres, which are reported by the business unless checked against a bill or meter.
export const EMISSION_KG_PER_LITRE = 2.68

const num = v => (v === '' || v === null || v === undefined || Number.isNaN(Number(v)) ? null : Number(v))
const round = (x, d = 0) => { const k = 10 ** d; return Math.round((x + Number.EPSILON) * k) / k }

export function pilotResult(base = {}, after = {}) {
  const bf = num(base.fuel), af = num(after.fuel), bs = num(base.spend), as = num(after.spend), bo = num(base.outage), ao = num(after.outage)
  const out = { complete: false, verified: !!after.verified, litres_saved: null, litres_pct: null, spend_saved: null, spend_pct: null, outage_change: null, co2_kg_month: null, co2_kg_year: null }
  if (bf !== null && af !== null && bf >= 0 && af >= 0) {
    out.complete = true
    out.litres_saved = round(bf - af, 1)
    out.litres_pct = bf > 0 ? round((bf - af) / bf * 100) : null
    out.co2_kg_month = round((bf - af) * EMISSION_KG_PER_LITRE)
    out.co2_kg_year = round((bf - af) * EMISSION_KG_PER_LITRE * 12)
  }
  if (bs !== null && as !== null && bs >= 0 && as >= 0) {
    out.spend_saved = round(bs - as)
    out.spend_pct = bs > 0 ? round((bs - as) / bs * 100) : null
  }
  if (bo !== null && ao !== null) out.outage_change = round(ao - bo, 1)
  out.basis = out.verified ? 'Checked against a bill or meter' : 'Reported by the business, not checked'
  return out
}

// ---- the follow-up a person in the operations desk records after an offer was taken up ----
const clean = s => String(s ?? '').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, '').trim()
export function validateFollowup(input = {}) {
  const errors = {}
  const months = Number(input.months)
  if (!Number.isInteger(months) || months < 1 || months > 60) errors.months = 'Months after the baseline must be a whole number from 1 to 60.'
  const fuel = num(input.fuel)
  if (fuel === null || fuel < 0 || fuel > 1e6) errors.fuel = 'Fuel used now, in litres a month, is required and cannot be negative.'
  const spend = num(input.spend)
  if (input.spend !== undefined && input.spend !== null && input.spend !== '' && (spend === null || spend < 0 || spend > 1e12)) errors.spend = 'Energy spend must be a number of zero or more.'
  const outage = num(input.outage)
  if (input.outage !== undefined && input.outage !== null && input.outage !== '' && (outage === null || outage < 0 || outage > 168)) errors.outage = 'Hours without power a week must be between 0 and 168.'
  const note = clean(input.note).slice(0, 2000)
  if (Object.keys(errors).length) return { ok: false, errors }
  return { ok: true, value: { months, monthly_fuel_litres: fuel, monthly_energy_spend: spend, outage_hours_week: outage, adopted_offer: !!input.adopted, verified: !!input.verified, note: note || null } }
}

// Result of one follow-up against the baseline the business gave at registration
export function followupResult(business, f) {
  return pilotResult({ fuel: business.monthly_fuel_litres, spend: business.monthly_energy_spend, outage: business.outage_hours_week },
    { fuel: f.monthly_fuel_litres, spend: f.monthly_energy_spend, outage: f.outage_hours_week, verified: f.verified })
}

// Totals across the businesses that have been followed up (latest follow-up for each). Checked and reported figures are kept apart.
export function summarisePilot(businesses = [], followups = []) {
  const by = new Map(businesses.map(b => [b.id, b]))
  const latest = new Map()
  for (const f of followups) {
    const cur = latest.get(f.business_id)
    if (by.has(f.business_id) && (!cur || String(f.created_at) > String(cur.created_at))) latest.set(f.business_id, f)
  }
  const s = { followed_up: 0, adopted: 0, checked: 0, litres_saved_month: 0, litres_saved_month_checked: 0, co2_kg_year: 0, co2_kg_year_checked: 0 }
  for (const [id, f] of latest) {
    const r = followupResult(by.get(id), f)
    if (!r.complete) continue
    s.followed_up++; if (f.adopted_offer) s.adopted++
    s.litres_saved_month += r.litres_saved; s.co2_kg_year += r.co2_kg_year
    if (f.verified) { s.checked++; s.litres_saved_month_checked += r.litres_saved; s.co2_kg_year_checked += r.co2_kg_year }
  }
  for (const k of ['litres_saved_month', 'litres_saved_month_checked']) s[k] = round(s[k], 1)
  return s
}
