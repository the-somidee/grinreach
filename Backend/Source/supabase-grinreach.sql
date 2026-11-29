-- GrinReach backend: businesses that register, and what happens to them. Safe to run more than once.
-- Run in the Supabase SQL editor. The Worker writes with SUPABASE_SECRET_KEY (already set for the other apps),
-- which bypasses row security. Nobody else gets in: the browser's public key can read and write nothing here.

create table if not exists public.rf_businesses (
  id uuid primary key default gen_random_uuid(),
  reference text not null unique,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- demo rows are synthetic and can be cleared from the admin without touching real ones
  is_demo boolean not null default false,
  source text not null default 'form' check (source in ('form', 'admin', 'demo')),
  status text not null default 'screened' check (status in ('screened', 'in_review', 'contacted', 'offer_made', 'funded', 'declined', 'closed')),
  -- stops the same business registering twice with the same contact
  dedupe_key text not null unique,

  -- what the business told us (no ID numbers, no bank details: never ask for them)
  business_name text not null check (char_length(business_name) between 2 and 120),
  contact_name text not null check (char_length(contact_name) between 2 and 120),
  email text check (email is null or char_length(email) <= 254),
  phone text check (phone is null or phone ~ '^\+?\d{7,15}$'),
  country_iso3 char(3) not null,
  sector text not null check (sector in ('farming', 'food_processing', 'retail_trade', 'manufacturing', 'services', 'other')),
  employees int not null check (employees between 0 and 500),
  years_operating numeric(4,1) not null check (years_operating between 0 and 80),
  has_account boolean not null,
  power_sources text[] not null default '{}',
  generator_share int check (generator_share between 0 and 100),
  outage_hours_week numeric(5,1) check (outage_hours_week between 0 and 168),
  monthly_fuel_litres numeric(12,1) check (monthly_fuel_litres >= 0),
  monthly_energy_spend numeric(18,2) check (monthly_energy_spend >= 0),
  currency char(3),
  finance_need text not null check (finance_need in ('energy_upgrade', 'farm_inputs', 'equipment', 'working_capital', 'none')),
  amount_requested numeric(18,2) check (amount_requested >= 0),

  -- consent is required to save a record, and we keep when and to which wording
  consent boolean not null check (consent),
  consent_at timestamptz not null default now(),
  consent_version text not null,

  -- what the pipeline worked out (see Backend/Source/core.js)
  green_score int check (green_score between 0 and 100),
  access_score int check (access_score between 0 and 100),
  readiness_score int check (readiness_score between 0 and 100),
  priority_score int check (priority_score between 0 and 100),
  tier text check (tier in ('priority', 'standard', 'low')),
  needs_info boolean not null default false,
  completeness int check (completeness between 0 and 100),
  offer text,
  rules_version text,
  screening jsonb not null default '{}'::jsonb,

  check (email is not null or phone is not null)
);
create index if not exists rf_businesses_created on public.rf_businesses (created_at desc);
create index if not exists rf_businesses_status on public.rf_businesses (status);
create index if not exists rf_businesses_country on public.rf_businesses (country_iso3);

-- Everything that happens to a record: registered, screened, moved, noted, deleted
create table if not exists public.rf_events (
  id bigint generated always as identity primary key,
  business_id uuid references public.rf_businesses (id) on delete set null,
  created_at timestamptz not null default now(),
  actor text not null,
  kind text not null check (kind in ('registered', 'screened', 'status', 'note', 'rescreened', 'deleted', 'followup')),
  from_status text,
  to_status text,
  note text check (note is null or char_length(note) <= 2000)
);
create index if not exists rf_events_business on public.rf_events (business_id, created_at);

-- Older copies of the events table were made before the follow-up kind existed: allow it there too
alter table public.rf_events drop constraint if exists rf_events_kind_check;
alter table public.rf_events add constraint rf_events_kind_check check (kind in ('registered', 'screened', 'status', 'note', 'rescreened', 'deleted', 'followup'));

-- Pilot follow-ups: the same questions asked again some months after a business took up an offer.
-- Compared with the baseline on the business record (fuel, spend, outage hours). Deleted with the business.
create table if not exists public.rf_followups (
  id uuid primary key default gen_random_uuid(),
  business_id uuid not null references public.rf_businesses (id) on delete cascade,
  created_at timestamptz not null default now(),
  created_by text not null,
  months_after int not null check (months_after between 1 and 60),
  monthly_fuel_litres numeric(12,1) not null check (monthly_fuel_litres >= 0),
  monthly_energy_spend numeric(18,2) check (monthly_energy_spend >= 0),
  outage_hours_week numeric(5,1) check (outage_hours_week between 0 and 168),
  adopted_offer boolean not null default false,
  -- true only when someone checked the numbers against a bill or a meter reading
  verified boolean not null default false,
  note text check (note is null or char_length(note) <= 2000)
);
create index if not exists rf_followups_business on public.rf_followups (business_id, created_at);

create or replace function public.rf_touch() returns trigger language plpgsql as $$
begin new.updated_at = now(); return new; end $$;
drop trigger if exists rf_businesses_touch on public.rf_businesses;
create trigger rf_businesses_touch before update on public.rf_businesses for each row execute function public.rf_touch();

-- Locked down: row security on and no policies, so only the Worker's secret key can read or write.
alter table public.rf_businesses enable row level security;
alter table public.rf_events enable row level security;
alter table public.rf_followups enable row level security;
revoke all on public.rf_businesses, public.rf_events, public.rf_followups from anon, authenticated;

-- Business contact details are personal data. Keep them away from Sharon's read-only role.
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'sharon_reader') then
    execute 'revoke all on public.rf_businesses, public.rf_events, public.rf_followups from sharon_reader';
  end if;
end $$;
