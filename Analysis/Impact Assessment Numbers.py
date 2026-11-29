"""Computes every number used in submission/Report/Impact Assessment.md from the dashboard data tables.
Run from the submission folder: python3 "Analysis/Impact Assessment Numbers.py"
Writes Analysis/Results/Impact Assessment Numbers.csv (one row per number, with the rule that produced it).
Nothing here is a forecast. Rows marked 'arithmetic' apply a stated assumption to a measured figure."""
import json, csv

D = "Dashboard/Data/"
load = lambda n: json.load(open(D + n + ".json"))["rows"]
out = []
def add(group, name, value, unit, kind, rule):
    out.append(dict(group=group, name=name, value=round(value, 2), unit=unit, kind=kind, rule=rule))

# 1. Targeting efficiency of outreach (measured on person-level survey, economies held out)
for r in load("person_lift"):
    c, a = r["contacted_pct"], r["reached_pct"]
    add("Targeting", f"Share of all adults without an account reached by contacting the top {c}%", a, "%", "measured", "person_lift.json")
    add("Targeting", f"Lift when contacting the top {c}% (reached divided by contacted)", a / c, "times", "arithmetic", "reached / contacted")
    # Untargeted outreach reaches a share equal to the share contacted (stated assumption: no better than chance)
    add("Targeting", f"Outreach effort avoided to reach {a}% of the unbanked, against contacting at random", (1 - c / a) * 100, "% fewer contacts", "arithmetic", "1 - contacted / reached; assumes random outreach reaches a share equal to the share contacted")

# 2. Resource-smart and unbanked (measured)
sq = {r["group"]: r for r in load("sp_quadrants")}
nb = sq["No account, uses a phone or the internet for farming information"]
add("Resource-smart", "Farm sellers with no account who already use a phone or the internet for farming information", nb["adults_m"], "million adults", "measured", "sp_quadrants.json")
farm_total = sum(r["adults_m"] for r in sq.values())
add("Resource-smart", "All farm sellers in the 90 economies asked", farm_total, "million adults", "measured", "sum of sp_quadrants.json")
no_acc = nb["adults_m"] + sq["No account, does not"]["adults_m"]
add("Resource-smart", "Farm sellers with no account", no_acc, "million adults", "measured", "sp_quadrants.json")
for p in (5, 10, 25):
    add("Scenario", f"Illustrative: {p}% of the {nb['adults_m']}m resource-smart unbanked farm sellers gain an account", nb["adults_m"] * p / 100, "million adults", "arithmetic", f"{p}% x measured group size; the {p}% is a what-if, not a forecast")

# 3. Climate exposure and resilience (association, ceiling if it were causal)
cl = {r["measure"]: r["value"] for r in load("sp_climate")}
hit_unb = cl["Of those, adults with no account"]
res = load("sp_resilience")[0]
p0 = res["without_account_pct"] / 100
odds0 = p0 / (1 - p0)
def p_after(orr):
    o = odds0 * orr
    return o / (1 + o)
add("Resilience", "Adults hit by severe weather who have no account", hit_unb, "million adults", "measured", "sp_climate.json")
add("Resilience", "Could not find emergency money in 30 days, no account", res["without_account_pct"], "%", "measured", "sp_resilience.json")
add("Resilience", "Could not find emergency money in 30 days, with account", res["with_account_pct"], "%", "measured", "sp_resilience.json")
for lab, orr in (("central", res["odds_ratio"]), ("low end of range", res["low"]), ("high end of range", res["high"])):
    pa = p_after(orr) * 100
    add("Resilience", f"Share unable to find emergency money if an account lowered the odds by the adjusted ratio ({lab}, odds ratio {orr})", pa, "%", "arithmetic", "baseline odds x odds ratio, converted back to a share; applies only if the association were causal")
    add("Resilience", f"Ceiling: adults hit and unbanked who would avoid that shortfall ({lab})", hit_unb * (p0 * 100 - pa) / 100, "million adults", "arithmetic", "hit and unbanked adults x (baseline share - new share); a ceiling, not a forecast")

# 4. Country screens (measured)
for r in load("quadrants"):
    add("Screen", f"Environmental screen: {r['quadrant']} countries", r["countries"], "countries", "measured", "quadrants.json")
    add("Screen", f"Environmental screen: {r['quadrant']} adults without an account", r["unbanked_m"], "million adults", "measured", "quadrants.json")
for r in load("readiness_groups"):
    add("Screen", f"Readiness screen: {r['group']} countries", r["countries"], "countries", "measured", "readiness_groups.json")
    add("Screen", f"Readiness screen: {r['group']} adults without an account", r["unbanked_m"], "million adults", "measured", "readiness_groups.json")

# 5. Priority markets
cs = load("countries")
pr = [c for c in cs if c["priority"]]
cf = [c for c in pr if c["confident_below"]]
add("Priority", "Priority countries", len(pr), "countries", "measured", "countries.json")
add("Priority", "Unbanked adults in priority countries", sum(c["unbanked_m"] for c in pr), "million adults", "measured", "countries.json")
add("Priority", "Confirmed priority countries", len(cf), "countries", "measured", "countries.json")
add("Priority", "Unbanked adults in confirmed priority countries", sum(c["unbanked_m"] for c in cf), "million adults", "measured", "countries.json")

# 6. Nigeria worked example
ng = next(c for c in cs if c["iso3"] == "NGA")
add("Nigeria", "Adults", ng["adults_m"], "million adults", "measured", "countries.json")
add("Nigeria", "Adults without an account", ng["unbanked_m"], "million adults", "measured", "countries.json")
wi = next(r for r in load("whatif") if r["iso3"] == "NGA")
g = {(a, b): v for a, b, v in wi["grid"]}
d10 = g[(10, 0)]
add("Nigeria", "Change in account ownership with +10 points of internet use", d10, "points", "model association", "whatif.json grid (10, 0)")
add("Nigeria", "Adults that change would represent", ng["adults_m"] * d10 / 100, "million adults", "arithmetic", "adults x change; association, not a cause")

# 7. Environmental watch item (measured association)
for r in load("controls"):
    if r["model"].startswith("Change 2017 to 2024"):
        add("Watch", f"{r['model']}: points of account growth per +10% CO2 per person (range {r['low']} to {r['high']})", r["effect"], "points", "measured", "controls.json")

w = csv.DictWriter(open("Analysis/Results/Impact Assessment Numbers.csv", "w", newline=""), fieldnames=list(out[0].keys()))
w.writeheader(); w.writerows(out)
for o in out:
    print(f"{o['group']:14s}{o['value']:>10}  {o['unit']:22s} {o['kind']:18s} {o['name'][:90]}")
