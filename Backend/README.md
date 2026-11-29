# GrinReach back end: from a dashboard to a working system

The dashboard shows where people are left out and which green offers fit. This back end is how that would run in real life: **businesses register, the system checks and scores them, and a person reviews and moves them through stages.** It is also the instrument a pilot needs to measure what the Impact Assessment says is not measured yet (metrics G4 and G5: offers bundled, and fuel use before any change).

Try it, no sign-in and no real data:

- Sign-up form: `grinreach.thesomidee.com/register/?demo=1`
- Operations desk: `grinreach.thesomidee.com/admin/?demo=1`

Register a test business in the form, open the operations desk, and it appears there, scored by the same code the server runs.

## How data enters and what happens to it

```
Business fills the form  ->  1 Check  ->  2 Enrich  ->  3 Screen  ->  4 Match  ->  5 Save  ->  6 Review  ->  7 Measure
 (or a field officer)        server       country      3 scores      first green   locked-down   a person     totals and
                             validates    tables       + a tier      offer         database      moves it     CSV export
```

| Step | What happens | Where |
|---|---|---|
| 1 Check | Required fields, ranges, a real country, a way to contact, consent. Rejects bots (hidden field), oversize bodies, repeat sign-ups and duplicates. | `Source/core.js` `validate`, `Source/routes.js` |
| 2 Enrich | The country is matched to the dashboard's tables: account ownership, priority list, firm surveys (generators, bank loans). | `Source/context.js` (built from `Dashboard/Data`) |
| 3 Screen | Three scores out of 100: **green fit**, **access need**, **readiness**. Each point is explained. They combine into a priority tier. | `Source/core.js` `screen`, `RULES` |
| 4 Match | Plain rules, first match wins: solar and battery loan for generator users, climate-smart input credit for farms, and so on. | `Source/core.js` |
| 5 Save | Supabase tables `rf_businesses` and `rf_events` (a history of every action). Row security is on with no public policies. | `Source/supabase-grinreach.sql`, `Source/db.js` |
| 6 Review | Admin sign-in. See why a record scored as it did, add notes, move it through allowed stages: screened, in review, contacted, offer made, funded, or declined or closed. | `Pages/admin.html`, `Source/routes.js` |
| 7 Measure | Overview counts, fuel baseline, CSV export. A business can be deleted on request. | same |

## What is stored

Business name, contact name, email or phone, country, sector, staff, years operating, whether it has an account, power sources, generator share, power cuts, fuel litres and spend, finance wanted and amount, consent (with date and wording version), the scores with their reasons, and an event history. **No ID numbers (BVN, NIN) and no bank details are ever collected.**

## The scoring rules (version `rf-rules-1`)

Priority = 0.4 x green fit + 0.3 x access need + 0.3 x readiness. Tier: priority from 60, standard from 35, otherwise low. A record is flagged "needs info" under 60 completeness.

| Group | Rules and points |
|---|---|
| Green fit (100) | runs a generator 30, generator gives half or more of power 20, power cuts 10+ hours a week 15 (5+ gives 8), buys fuel monthly 15, farming or food processing 10, not already on solar 10 |
| Access need (100) | no account 40, country under 75 in 100 adults with an account 20, country on the priority list 10 (confirmed adds 10), country under 25 in 100 firms with a bank loan 20 |
| Readiness (100) | operating 1+ years 25 (3+ years 50), a worker besides the owner 15, email and phone 10 (one 5), amount stated 15, a stated need 10 |

**These are starting rules set by the author. They are not a credit score and are not validated against repayment.** A lender must still run its own identity and credit checks. A pilot should calibrate them. The page `Scoring rules` in the operations desk lists them exactly as the pipeline runs them.

## API

| Route | Who | What |
|---|---|---|
| `GET /api/rf/status` | anyone | is the database ready (is sign-up open) |
| `POST /api/rf/register` | anyone | a registration. Answers with a reference and a first idea, never the scores |
| `GET /api/rf/admin/overview`, `businesses`, `business?id=`, `export` | admin | totals, list, one record with its history, CSV |
| `POST /api/rf/admin/status`, `note`, `rescreen`, `delete`, `demo` | admin | move a record (only allowed next stages), add a note, run the rules again, delete, load or clear demo data |

Admin means a signed-in Supabase account listed in the site's `ADMIN_EMAILS`. Admin routes sit behind the site's existing sign-in check.

## Files

```
Backend/
  Source/   core.js (the rules), routes.js and db.js (the API), demo.js (synthetic data), context.js (country table, generated),
            supabase-grinreach.sql (tables), headers.rf (security headers)
  Pages/    register.html, admin.html (templates), rf.css
  Build/    the built pages (core and country table inlined, so the demo runs the real code)
  Tests/    core, routes and browser tests, SQL test, a local dev server
  SETUP-grinreach.md   the steps to switch it on
```

## Run it and test it

```bash
python3 "Analysis/Build Backend Context.py"      # country table from the dashboard data
python3 "Analysis/Build Backend.py"              # build the two pages
node --test Backend/Tests/core.test.mjs Backend/Tests/routes.test.mjs      # 25 tests, no install needed (Node 22+)
node Backend/Tests/dev-server.mjs 8790           # try both pages locally, with a fake database
bash Backend/Tests/sql-test.sh                   # the SQL on a throwaway real Postgres (18 checks)
node --test Backend/Tests/browser.test.mjs       # 8 browser tests (needs Playwright; set AXE_PATH for accessibility scans)
```

Local sign-in for the dev server: `admin@example.com` / `correct horse` (not a real account).

To deploy into the website repository (changes files only, nothing goes live until merged):

```bash
python3 "Analysis/Deploy Backend.py" <path to the website repo>
```

Then follow `SETUP-grinreach.md` (run the SQL once in Supabase).

## What was tested

- Core: validation, scoring, matching, completeness, deterministic output, CSV safety (25 tests with the server routes).
- Server routes against an in-memory copy of the database with the same unique keys: registration, duplicates, spam, size, closed state, every admin action, admin-only access, deletion, demo load and clear, hostile text.
- The SQL on real Postgres 16: runs twice, constraints, duplicate keys, no access for the public key, signed-in users or Sharon's role.
- Pages in a real browser under the real security headers: validation, steps, saving, admin sign-in, list, filters, record panel, moving stages, notes, CSV download, deletion, the demo, phone width, and an axe accessibility scan of every screen.
- The real Worker bundled with the site and run in Cloudflare's local runtime: sign-ups closed with no database, bad forms get field messages, admin routes refuse visitors, headers served.

## Limits and next steps

- Not tested against a live Supabase project (the SQL is tested on real Postgres, the API against a fake). The first real run is the check.
- Scores are screening aids from starting rules. Calibrate them in a pilot against outcomes.
- Fuel figures are self-reported. Check them against bills.
- Trying to register the same business and contact twice returns a message that says it is already on file. That tells a stranger the pair exists. For a public launch, change it to a neutral message.
- Demo records are marked and kept out of the live totals and the export unless asked for. Re-screen all works a batch of 20 at a time, to stay inside a Worker's request limit.
- The in-Worker rate brake is per instance. Add a Cloudflare rate-limiting rule for a hard limit.
- The admin list loads up to 5,000 records and filters in the browser. Move filters to the server beyond that.
- Not built: email or SMS to applicants, file uploads (bills), multi-user roles beyond the admin list, a lender-facing portal.
- Before collecting real businesses' details: a privacy notice, a review of the consent wording, and the data protection law of each country involved.
