# GrinReach operations desk: setup guide

This adds a working intake system to thesomidee.com:

- `/grinreach/register/` is a form where a business registers.
- `/grinreach/admin/` is where you review them (admin sign-in) or explore a demo (no sign-in).
- `/api/rf/...` is the Worker behind both (`worker/rf/`).

Until you do step 1, the form says "Pilot sign-ups are not open yet" and the admin shows "The database is not set up yet". The demo works either way, and nothing is stored on a server.

## Step 1: create the tables (once)

1. Open your Supabase project, then SQL Editor.
2. Paste the whole of `supabase-grinreach.sql` and run it. It is safe to run more than once.

It creates two tables, `rf_businesses` and `rf_events`. Row security is on and there are no public policies, so the browser's public key can read and write nothing there. Only the Worker, using `SUPABASE_SECRET_KEY` (already set for your other apps), can. It also keeps the tables away from Sharon's read-only database role, because they hold contact details.

No new secret and no new variable are needed.

## Step 2: check it

1. Open `/grinreach/register/`. The yellow "not open" notice should be gone.
2. Open `/grinreach/admin/` and sign in with an account in `ADMIN_EMAILS` (the same one you use for `/admin`). If you are already signed in at `/admin` in this browser, the page picks that up.
3. On the Businesses tab, press **Load demo data**. Forty made-up businesses appear. **Clear demo data** removes only those, never real ones.

## Step 3 (recommended): a hard limit on sign-ups

The Worker slows repeat sign-ups from one place, but only per Worker instance. For a real limit, add a Cloudflare rate-limiting rule: Security, then Rate limiting rules, on `/api/rf/register`, for example 10 requests per 10 minutes per IP.

## Before you collect real businesses' details

This is a pilot tool, not legal advice. Check these first:

- The consent wording on the form (`consent-1`) and a short privacy notice that says who sees the data and for how long you keep it.
- Nigeria's data protection law (NDPA 2023) and the law of any country you register businesses in.
- Never add fields for ID numbers (BVN, NIN) or bank details. The system is built not to need them.
- Use **Delete this business** in the admin when someone asks to be removed.

## What it will not do

- It does not decide loans. Scores are a screening aid from starting rules the author set. They are not validated against repayment.
- Fuel figures are what the business reports. A pilot should check them against bills.

## Files

| File | What it is |
|---|---|
| `worker/rf/core.js` | The rules: validation, scoring, offer matching. Also runs in the demo, so the demo is the real logic. |
| `worker/rf/routes.js`, `db.js` | The API and storage |
| `worker/rf/context.js` | The country table (same numbers as the GrinReach dashboard) |
| `worker/index.js` | Four small lines that mount the routes |
| `public/grinreach/register/`, `admin/` | The two pages |
| `supabase-grinreach.sql` | The tables |
| `public/_headers`, `public/robots.txt` | Security headers and a robots rule for the two pages |

Source and tests live in the hackathon repository under `submission/Backend/`. Re-deploy after any change with `python3 "Analysis/Deploy Backend.py" <website repo>`.
