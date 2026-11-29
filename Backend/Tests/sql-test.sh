#!/bin/bash
# Tests supabase-grinreach.sql on a throwaway local Postgres. Run: bash Backend/Tests/sql-test.sh
# It stubs the Supabase roles (anon, authenticated, service_role, sharon_reader) so the policies can be checked for real.
set -u
BIN=/usr/lib/postgresql/16/bin
DIR=$(mktemp -d)
PORT=55432
cleanup() { sudo -u postgres "$BIN/pg_ctl" -D "$DIR/data" stop -m immediate >/dev/null 2>&1; }
trap cleanup EXIT
chown postgres "$DIR"
sudo -u postgres "$BIN/initdb" -D "$DIR/data" -A trust >/dev/null 2>&1 || { echo "initdb failed"; exit 1; }
sudo -u postgres "$BIN/pg_ctl" -D "$DIR/data" -o "-p $PORT -k /tmp" -l "$DIR/log" start -w >/dev/null 2>&1 || { echo "start failed"; cat "$DIR/log"; exit 1; }
P="psql -h /tmp -p $PORT -U postgres -v ON_ERROR_STOP=1 -q -t -A"
SQL="$(dirname "$0")/../Source/supabase-grinreach.sql"
$P -c "create role anon nologin; create role authenticated nologin; create role service_role nologin bypassrls; create role sharon_reader nologin;" -d postgres
$P -d postgres -c "grant all on schema public to anon, authenticated, service_role, sharon_reader; alter default privileges in schema public grant select on tables to sharon_reader, anon, authenticated; alter default privileges in schema public grant all on tables to service_role;"
$P -d postgres -f "$SQL" && echo "migration 1: ok"
$P -d postgres -f "$SQL" && echo "migration 2 (run twice): ok"

fail=0
check() { # name, expected, command
  out=$($P -d postgres -c "$3" 2>&1); if [[ "$out" == *"$2"* ]]; then echo "PASS $1"; else echo "FAIL $1: expected '$2', got '$out'"; fail=1; fi
}
ROW="insert into rf_businesses (reference, dedupe_key, business_name, contact_name, email, country_iso3, sector, employees, years_operating, has_account, finance_need, consent, consent_version)"
check "service role can insert" "1" "set role service_role; $ROW values ('RF-AAA111','a|x','Mill','Ann','a@x.com','NGA','farming',3,2,false,'none',true,'consent-1'); select count(*) from rf_businesses where reference='RF-AAA111';"
check "duplicate dedupe_key blocked" "duplicate key" "set role service_role; $ROW values ('RF-AAA112','a|x','Mill','Ann','a@x.com','NGA','farming',3,2,false,'none',true,'consent-1');"
check "duplicate reference blocked" "duplicate key" "set role service_role; $ROW values ('RF-AAA111','b|x','Mill','Ann','a@x.com','NGA','farming',3,2,false,'none',true,'consent-1');"
check "consent must be true" "violates check constraint" "set role service_role; $ROW values ('RF-AAA113','c|x','Mill','Ann','a@x.com','NGA','farming',3,2,false,'none',false,'consent-1');"
check "needs an email or a phone" "violates check constraint" "set role service_role; $ROW values ('RF-AAA114','d|x','Mill','Ann',null,'NGA','farming',3,2,false,'none',true,'consent-1');"
check "bad sector blocked" "violates check constraint" "set role service_role; $ROW values ('RF-AAA115','e|x','Mill','Ann','a@x.com','NGA','mining',3,2,false,'none',true,'consent-1');"
check "bad phone blocked" "violates check constraint" "set role service_role; insert into rf_businesses (reference, dedupe_key, business_name, contact_name, email, phone, country_iso3, sector, employees, years_operating, has_account, finance_need, consent, consent_version) values ('RF-AAA116','f|x','Mill','Ann','a@x.com','12','NGA','farming',3,2,false,'none',true,'consent-1');"
check "employees out of range blocked" "violates check constraint" "set role service_role; $ROW values ('RF-AAA117','g|x','Mill','Ann','a@x.com','NGA','farming',9999,2,false,'none',true,'consent-1');"
check "bad status blocked" "violates check constraint" "set role service_role; update rf_businesses set status='approved' where reference='RF-AAA111';"
check "anon cannot read" "permission denied" "set role anon; select count(*) from rf_businesses;"
check "anon cannot insert" "permission denied" "set role anon; $ROW values ('RF-AAA118','h|x','Mill','Ann','a@x.com','NGA','farming',3,2,false,'none',true,'consent-1');"
check "signed-in users cannot read" "permission denied" "set role authenticated; select count(*) from rf_businesses;"
check "signed-in users cannot read events" "permission denied" "set role authenticated; select count(*) from rf_events;"
check "Sharon's role cannot read businesses" "permission denied" "set role sharon_reader; select count(*) from rf_businesses;"
check "Sharon's role cannot read events" "permission denied" "set role sharon_reader; select count(*) from rf_events;"
check "updated_at moves on update" "t" "set role service_role; select pg_sleep(0.05); update rf_businesses set status='in_review' where reference='RF-AAA111'; select updated_at > created_at from rf_businesses where reference='RF-AAA111';"
FU="insert into rf_followups (business_id, created_by, months_after, monthly_fuel_litres) select id, 'test', 3, 120 from rf_businesses where reference='RF-AAA111'"
check "service role can add a follow-up" "1" "set role service_role; $FU; select count(*) from rf_followups;"
check "follow-up months must be 1 to 60" "violates check constraint" "set role service_role; insert into rf_followups (business_id, created_by, months_after, monthly_fuel_litres) select id, 't', 0, 1 from rf_businesses where reference='RF-AAA111';"
check "follow-up fuel cannot be negative" "violates check constraint" "set role service_role; insert into rf_followups (business_id, created_by, months_after, monthly_fuel_litres) select id, 't', 3, -1 from rf_businesses where reference='RF-AAA111';"
check "follow-up outage hours are capped at 168" "violates check constraint" "set role service_role; insert into rf_followups (business_id, created_by, months_after, monthly_fuel_litres, outage_hours_week) select id, 't', 3, 1, 169 from rf_businesses where reference='RF-AAA111';"
check "follow-up needs a real business" "violates foreign key" "set role service_role; insert into rf_followups (business_id, created_by, months_after, monthly_fuel_litres) values (gen_random_uuid(), 't', 3, 1);"
check "events accept the follow-up kind" "followup" "set role service_role; insert into rf_events (actor, kind) values ('t', 'followup'); select kind from rf_events where kind='followup' limit 1; delete from rf_events where kind='followup';"
check "anon cannot read follow-ups" "permission denied" "set role anon; select count(*) from rf_followups;"
check "signed-in users cannot read follow-ups" "permission denied" "set role authenticated; select count(*) from rf_followups;"
check "Sharon's role cannot read follow-ups" "permission denied" "set role sharon_reader; select count(*) from rf_followups;"
check "event keeps after the business is deleted" "0" "set role service_role; insert into rf_events (business_id, actor, kind) select id, 'test', 'registered' from rf_businesses where reference='RF-AAA111'; delete from rf_businesses where reference='RF-AAA111'; select count(*) from rf_events where business_id is not null;"
check "event row survives with a null business" "1" "set role service_role; select count(*) from rf_events where business_id is null;"
check "follow-ups go when the business is deleted" "0" "set role service_role; select count(*) from rf_followups;"
exit $fail
