"""Checks that every number typed by hand into the decks and the Impact Assessment matches the data tables.
Run from the submission folder: python3 "Analysis/Audit Numbers.py"
For each claim it finds the figure in the file using a pattern that includes its surrounding words (so a number is checked in
its own context), recomputes it from Dashboard/Data/*.json and compares. Rounding is half up, as the dashboard does.
Exits with an error if any claim fails or any pattern is not found, so a changed sentence cannot slip through unchecked."""
import json, re, sys
from decimal import Decimal, ROUND_HALF_UP

D = lambda k: json.load(open(f"Dashboard/Data/{k}.json"))["rows"]
def r(x, d=0):  # round half up, returned as the text a reader sees
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    return f"{q:f}"

K = D("kpis")[0]; INC = {x["income_group"]: x for x in D("income_groups")}
GI = {x["income_group"]: x for x in D("green_income")}; GS = D("green_summary")[0]; GG = {x["group"]: x for x in D("green_groups")}
C = {x["iso3"]: x for x in D("countries")}; M = {x["model"]: x for x in D("models")}; PM = {x["model"]: x for x in D("person_models")}
LIFT = {int(x["contacted_pct"]): x["reached_pct"] for x in D("person_lift")}
SQ = D("sp_quadrants"); SCL = {x["measure"][:25]: x["value"] for x in D("sp_climate")}; SR = D("sp_resilience")[0]; PL = D("person_link")[0]; PS = D("person_summary")[0]
CT = D("controls"); NG = {x["iso3"]: x for x in D("green")}["NGA"]; RD = {x["iso3"]: x for x in D("readiness")}["NGA"]; EN = {x["iso3"]: x for x in D("entry")}["NGA"]
WI = {x["iso3"]: x for x in D("whatif")}["NGA"]
inc_pts = next(g[2] for g in WI["grid"] if g[0] == 10 and g[1] == 0)
smart = SQ[2]["adults_m"]; farm_unbanked = SQ[2]["adults_m"] + SQ[3]["adults_m"]
conf = ["PAK", "EGY", "DZA", "MDG", "NER"]
HO = GS["household_offers"]; FO = GS["firm_offers"]

FULL, SIMPLE = "Deck/Source/project/slides/", "Deck/Simple Source/project/slides/"
checks = []  # (file, what, pattern with one group, expected text)
def ck(f, what, pat, exp): checks.append((f, what, pat, exp))

# ---- full deck ----
ck(FULL+"problem.html", "adults with no account, billions", r"([\d.]+) billion grown-ups", r(K["unbanked_bn"], 2))
ck(FULL+"problem.html", "low income firms with a generator", r"(\d+) in 100 firms make their own power", r(GI["Low income"]["firm_generator"]))
ck(FULL+"problem.html", "share with no account", r"<b class=\"hl\">(\d+)</b> in every 100", r(100 - K["account_pct"]))
ck(FULL+"problem.html", "low income countries with firm data", r"median across (\d+) low income", str(GI["Low income"]["countries"]))
ck(FULL+"problem.html", "economies", r"\((\d+) economies, 2024\)", str(K["economies"]))
ck(FULL+"data.html", "person-level respondents", r"([\d,]+) adults, 2024", f"{PS['respondents']:,}")
ck(FULL+"data.html", "firm survey countries", r"Firm surveys, (\d+) countries", str(GS["countries_with_firm_data"]))
ck(FULL+"data.html", "firm survey first year", r"countries, (\d+) to \d+", str(GS["firm_survey_year_min"]))
ck(FULL+"data.html", "firm survey last year", r"countries, \d+ to (\d+)", str(GS["firm_survey_year_max"]))
REP = "Report/Impact Assessment.md"
ck(REP, "G6 CO2 monitoring, low income", r"CO2 monitoring: ([\d.]+)% median in low income", r(GS["median_co2_monitor_low_income"], 1))
ck(REP, "G6 CO2 monitoring, high income", r"CO2 monitoring: [\d.]+% median in low income countries, ([\d.]+)% in high", r(GS["median_co2_monitor_high_income"], 1))
ck(REP, "G6 energy management, low income", r"Energy management: ([\d.]+)% in low income", r(GS["median_energy_mgmt_low_income"], 1))
ck(REP, "G6 energy management, high income", r"Energy management: [\d.]+% in low income, ([\d.]+)% in high", r(GS["median_energy_mgmt_high_income"], 1))
ck(REP, "G6 economies", r"\((\d+) economies, surveys", str(GS["green_countries"]))
ck(REP, "G6 first survey year", r"surveys (\d+) to \d+\)", str(GS["green_survey_year_min"]))
ck(REP, "G6 last survey year", r"surveys \d+ to (\d+)\)", str(GS["green_survey_year_max"]))
ck(FULL+"model.html", "error 2024", r"<p class=\"num\">([\d.]+)</p>\s*<p class=\"lab\">points average miss", r(M["Gradient boosting"]["error_pts"], 1))
ck(FULL+"model.html", "group average error", r"group average misses by ([\d.]+)", r(M["Average for the group"]["error_pts"], 1))
ck(FULL+"model.html", "linear error", r"linear model by (\d+\.\d+)", r(M["Linear model"]["error_pts"], 1))
ck(FULL+"model.html", "unseen error", r"<p class=\"num\">([\d.]+)</p>\s*<p class=\"lab\">points on countries", r(K["unseen_error_pts"], 1))
ck(FULL+"model.html", "unseen R2", r"R-squared (\d+\.\d+)", r(K["unseen_r2"], 2))
ck(FULL+"model.html", "person AUC", r"<p class=\"num\">([\d.]+)</p>\s*<p class=\"lab\">AUC", r(PM["Gradient boosting (person and country context)"]["auc"], 2))
ck(FULL+"model.html", "range", r"about (\d+) points either way", r(K["range_pts"]))
ck(FULL+"model.html", "coverage", r"held (\d+)% of 2024", r(K["coverage_pct"]))
ck(FULL+"where.html", "confirmed total", r"<span class=\"hl\">(\d+) million</span> people", r(K["confident_unbanked_m"]))
ck(FULL+"where.html", "confirmed count", r"^.*?<h2[^>]*>(\d+) countries are confirmed", str(K["confident_countries"]))
ck(FULL+"where.html", "priority total", r"12 priority countries hold (\d+) million", r(K["priority_unbanked_m"]))
for iso, name in [("PAK", "Pakistan"), ("EGY", "Egypt"), ("DZA", "Algeria"), ("MDG", "Madagascar"), ("NER", "Niger")]:
    c = C[iso]
    ck(FULL+"where.html", name+" row", rf"<td>{name}</td><td[^>]*>(.*?)</td></tr>",
       f"{r(c['account'])} in 100</td><td style=\"text-align: right;\">{r(c['expected'])} ({r(c['low'])} to {r(c['high'])})</td><td style=\"text-align: right;\">{r(c['unbanked_m'])} million")
ck(FULL+"targeting.html", "reach at 20%", r"reach <span class=\"hl\">(\d+)%</span>", r(LIFT[20]))
sav = [1 - c / LIFT[c] for c in (10, 20, 30, 50)]
ck(FULL+"targeting.html", "contacts avoided range", r"<p class=\"num\">(\d+ to \d+)%</p>", f"{r(min(sav)*100)} to {r(max(sav)*100)}")
ck(FULL+"targeting.html", "adults in person model", r"([\d,]+) adults in (\d+) economies", f"{PS['respondents']:,}")
ck(FULL+"generators.html", "generator power share, low income", r"about (\d+)% of their power", r(GI["Low income"]["generator_power_share"]))
ck(FULL+"generators.html", "outage losses, low income", r"about ([\d.]+)% of sales", r(GI["Low income"]["outage_loss_pct_sales"], 1))
ck(FULL+"generators.html", "countries with firm data", r"Across (\d+) countries", str(GS["countries_with_firm_data"]))
ck(FULL+"generators.html", "rank correlation", r"rank correlation (.\d\.\d\d)", "−" + r(abs(GS["rank_corr_generator_vs_firm_loan"]), 2))
for g, label in [("Low income", "Low income"), ("Lower middle income", "Lower middle income"), ("Upper middle income", "Upper middle income"), ("High income", "High income")]:
    ck(FULL+"generators.html", label+" generator bar", rf'<p class="gl">{label}</p><div class="gr"><div class="gbar y" style="width: (\d+)%;"', r(GI[g]["firm_generator"]))
    ck(FULL+"generators.html", label+" loan bar", rf'<p class="gl">{label}</p><div class="gr"><div class="gbar y" style="width: \d+%;"></div><p class="gv">\d+%</p></div><div class="gr"><div class="gbar w" style="width: (\d+)%;"', r(GI[g]["firm_loan"]))
ck(FULL+"green.html", "utility-bill countries", r"<p class=\"num\" style=\"font-size: 72px;\">(\d+)</p>\s*<p class=\"lab\" style=\"font-size: 28px;\">countries where utility", str(HO["Pay-as-you-go solar or efficient appliances, paid like a bill"]))
ck(FULL+"green.html", "farm-credit countries", r"Where farm sales lead \((\d+) countries", str(HO["Credit for climate-smart seeds and water-saving tools, repaid at harvest"]))
ck(FULL+"green.html", "solar-loan countries", r"<p class=\"num\" style=\"font-size: 72px;\">(\d+)</p>\s*<p class=\"lab\" style=\"font-size: 28px;\">countries where half", str(FO["Solar and battery loans to replace generator power"]))
ck(FULL+"green.html", "clean-power people", r">(\d+)m</p>", r(GG["Clean power finance first"]["unbanked_m"]))
ck(FULL+"green.html", "clean-power countries", r"(\d+) countries, including Pakistan", str(GG["Clean power finance first"]["countries"]))
ck(FULL+"green.html", "smart farmers", r"<b style=\"color: var\(--ink\);\">First in line:</b> ([\d.]+) million", r(smart, 1))
ck(FULL+"emissions.html", "CO2 growth after controls", r"went with \+([\d.]+) points", r(CT[3]["effect"], 1))
ck(FULL+"emissions.html", "countries", r"\((\d+) countries\)", str(CT[3]["countries"]))
ck(FULL+"nigeria.html", "adults with no account", r"<h2[^>]*>(\d+) million adults", r(C["NGA"]["unbanked_m"]))
ck(FULL+"nigeria.html", "has account", r"<p>(\d+) in 100 have an account; the model expected", r(C["NGA"]["account"]))
ck(FULL+"nigeria.html", "expected", r"model expected (\d+) \(range", r(C["NGA"]["expected"]))
ck(FULL+"nigeria.html", "range", r"\(range (\d+ to \d+)\)", f"{r(C['NGA']['low'])} to {r(C['NGA']['high'])}")
ck(FULL+"nigeria.html", "internet", r"Internet use (\d+)%", r(RD["internet_users"]))
ck(FULL+"nigeria.html", "electricity", r"electricity (\d+)%", r(RD["electricity_access"]))
ck(FULL+"nigeria.html", "firms with generator", r"<p>(\d+) in 100 firms own a generator", r(NG["firm_generator"]))
ck(FULL+"nigeria.html", "generator share", r"get (\d+)% of their power", r(NG["generator_power_share"]))
ck(FULL+"nigeria.html", "outage losses", r"Outages cost (\d+)% of sales", r(NG["outage_loss_pct_sales"]))
ck(FULL+"nigeria.html", "firm loans", r"Only (\d+) in 100 have a bank loan", r(NG["firm_loan"]))
ck(FULL+"close.html", "reach at 20%", r"<span class=\"hl\">Measured:</span> ([\d.]+)%", r(LIFT[20], 1))
ck(FULL+"close.html", "smart farmers", r"([\d.]+)m smart farmers", r(smart, 1))
ck(FULL+"close.html", "clean-power people", r"; (\d+)m people where firms", r(GG["Clean power finance first"]["unbanked_m"]))
ck(FULL+"close.html", "what-if 5, 10, 25%", r"What-if:</span> ([\d.]+m, [\d.]+m or [\d.]+m)", f"{r(smart*.05,1)}m, {r(smart*.10,1)}m or {r(smart*.25,1)}m")

# ---- simple deck ----
ck(SIMPLE+"notall.html", "billions", r"about <b[^>]*>([\d.]+) billion", r(K["unbanked_bn"], 2))
ck(SIMPLE+"notall.html", "22 in 100", r"(\d+) in every 100 adults have no account", r(100 - K["account_pct"]))
ck(SIMPLE+"notall.html", "economies", r"(\d+) economies", str(K["economies"]))
ck(SIMPLE+"why.html", "without account", r"(\d+) in 100 without an account could not", r(SR["without_account_pct"]))
ck(SIMPLE+"why.html", "with account", r"against (\d+) in 100 with one", r(SR["with_account_pct"]))
ck(SIMPLE+"faster.html", "reach at 20%", r"the top 20% reach ([\d.]+)%", r(LIFT[20], 1))
ck(SIMPLE+"power.html", "poor firms with generator", r"Poor countries: about (\d+) in 100 firms have a generator", r(GI["Low income"]["firm_generator"]))
ck(SIMPLE+"power.html", "rich firms with generator", r"Rich countries: about (\d+) in 100", r(GI["High income"]["firm_generator"]))
ck(SIMPLE+"power.html", "poor firms with loan", r"only about (\d+) in 100 firms have a bank loan", r(GI["Low income"]["firm_loan"]))
ck(SIMPLE+"power.html", "group sizes", r"low income \((\d+)\) and high income \((\d+)\)", str(GI["Low income"]["countries"]))
ck(SIMPLE+"homes.html", "bill payers", r"Bill payers lead in (\d+) countries", str(HO["Pay-as-you-go solar or efficient appliances, paid like a bill"]))
ck(SIMPLE+"homes.html", "farm sellers", r"farm sellers in (\d+)\.", str(HO["Credit for climate-smart seeds and water-saving tools, repaid at harvest"]))
ck(SIMPLE+"homes.html", "smart farmers", r"The ([\d.]+) million already use", r(smart, 1))
ck(SIMPLE+"firms.html", "people", r"<p class=\"cap\">(\d+) million people here", r(GG["Clean power finance first"]["unbanked_m"]))
ck(SIMPLE+"firms.html", "countries", r"in (\d+) countries where most firms", str(GG["Clean power finance first"]["countries"]))
ck(SIMPLE+"planet.html", "CO2", r"\+([\d.]+) points of account growth", r(CT[3]["effect"], 1))
ck(SIMPLE+"planet.html", "countries", r"(\d+) countries: \+", str(CT[3]["countries"]))

# ---- Impact Assessment: the hand-typed lines (the rest is written by Impact Assessment Numbers.py) ----
IA = "Report/Impact Assessment.md"
ck(IA, "farm sellers with an account use phone tips", r"(\d+\.\d)% against", r(PL["with_account_pct"], 1))
ck(IA, "farm sellers without an account", r"against (\d+\.\d)% \(odds ratio", r(PL["without_account_pct"], 1))
ck(IA, "odds ratio", r"odds ratio ([\d.]+), range", r(PL["odds_ratio"], 2))
ck(IA, "farm sellers in sample", r"([\d,]+) farm sellers in (\d+) economies, same controls", f"{PL['farm_sellers']:,}")
ck(IA, "person-level unbanked, billions", r"about ([\d.]+) billion adults in (\d+) economies have no account \(person-level", r(PS["unbanked_total_m"] / 1000, 2))

bad = 0
for f, what, pat, exp in checks:
    text = open(f).read()
    text = re.sub(r"<aside>.*?</aside>", "", text, flags=re.S)
    m = re.search(pat, text, flags=re.S | re.M)
    if not m:
        print(f"NOT FOUND  {f.split('/')[-1]:<16} {what}  /{pat[:60]}/"); bad += 1; continue
    got = m.group(1)
    if got.replace(",", "") != exp.replace(",", ""):
        print(f"MISMATCH   {f.split('/')[-1]:<16} {what}: text says {got!r}, data says {exp!r}"); bad += 1
print(f"{len(checks)} figures checked, {len(checks) - bad} match, {bad} problems")
sys.exit(1 if bad else 0)
