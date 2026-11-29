// Synthetic demo businesses. Every record is made up by a seeded random generator and labelled DEMO:
// names start with "DEMO", emails use example.com (a reserved domain), and nothing here describes a real person or firm.
// The numbers are invented inputs to show the pipeline working, not findings.
import { SECTORS } from './core.js'

function mulberry32(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6D2B79F5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const DEMO_COUNTRIES = ['NGA', 'PAK', 'EGY', 'NER', 'MDG', 'KEN', 'BGD', 'IND', 'DZA', 'IDN', 'GHA', 'IRQ', 'BRA', 'TUR', 'ZAF', 'POL', 'THA', 'MYS', 'CHL', 'TZA']
const CURRENCY = { NGA: 'NGN', PAK: 'PKR', EGY: 'EGP', NER: 'XOF', MDG: 'MGA', KEN: 'KES', BGD: 'BDT', IND: 'INR', DZA: 'DZD', IDN: 'IDR', GHA: 'GHS', IRQ: 'IQD', BRA: 'BRL', TUR: 'TRY', ZAF: 'ZAR', POL: 'PLN', THA: 'THB', MYS: 'MYR', CHL: 'CLP', TZA: 'TZS' }
const KINDS = {
  farming: ['Maize farm', 'Rice growers', 'Poultry farm', 'Vegetable growers'],
  food_processing: ['Cassava mill', 'Fish smokehouse', 'Bakery', 'Oil press'],
  retail_trade: ['Provisions shop', 'Phone and solar kiosk', 'Hardware store'],
  manufacturing: ['Tailoring workshop', 'Block moulding', 'Furniture workshop'],
  services: ['Cold room hire', 'Print shop', 'Salon'],
  other: ['Cooperative'],
}

// n synthetic form submissions, the same every time for the same seed
export function demoInputs(n = 40, seed = 2026) {
  const rnd = mulberry32(seed)
  const pick = a => a[Math.floor(rnd() * a.length)]
  const sectors = Object.keys(SECTORS)
  const out = []
  for (let i = 1; i <= n; i++) {
    const sector = pick(sectors)
    const iso = pick(DEMO_COUNTRIES)
    const gen = rnd() < 0.5
    const solar = rnd() < 0.22
    const grid = rnd() < 0.7
    const power = [...(grid ? ['grid'] : []), ...(gen ? ['generator'] : []), ...(solar ? ['solar'] : [])]
    if (!power.length) power.push('none')
    const fuel = gen ? Math.round(40 + rnd() * 420) : null
    const full = rnd() < 0.7
    out.push({
      business_name: `DEMO ${pick(KINDS[sector])} ${String(i).padStart(2, '0')}`,
      contact_name: `Demo Contact ${i}`,
      email: `demo.contact.${i}@example.com`,
      phone: rnd() < 0.6 ? `+000${String(1000000 + Math.floor(rnd() * 8999999))}` : '',
      country_iso3: iso, sector,
      employees: Math.floor(rnd() * 25),
      years_operating: Math.round(rnd() * 120) / 10,
      has_account: rnd() < 0.45,
      power_sources: power,
      generator_share: gen && full ? Math.round(20 + rnd() * 75) : '',
      outage_hours_week: full ? Math.round(rnd() * 28) : '',
      monthly_fuel_litres: full && fuel ? fuel : '',
      monthly_energy_spend: full && fuel ? fuel * Math.round(500 + rnd() * 700) : '',
      currency: CURRENCY[iso],
      finance_need: pick(['energy_upgrade', 'farm_inputs', 'equipment', 'working_capital', 'working_capital', 'none']),
      amount_requested: rnd() < 0.75 ? Math.round(1 + rnd() * 40) * 100000 : '',
      consent: true,
    })
  }
  return out
}
