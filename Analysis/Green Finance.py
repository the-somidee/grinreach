"""Part two of the Finance question: how fintechs can encourage responsible consumption, resource-efficient production
and environmentally sustainable investment while they widen access.
Run from the submission folder after Build Dashboard Data.py: python3 "Analysis/Green Finance.py"

Reads
  Data/Raw/Finance/World Bank Indicators/Enterprise Surveys Long.csv   (firm surveys, country level, latest survey per country)
  Dashboard/Data/countries.json, entry.json, pressure.json, readiness.json   (earlier steps)
Writes
  Dashboard/Data/green.json           one row per country: firm energy and finance facts, and the matched green offer
  Dashboard/Data/green_summary.json   headline numbers
  Dashboard/Data/green_groups.json    countries and people in each firm energy and credit group
  Analysis/Results/Green Finance Summary.csv

What is measured and what is not
  Measured: firm survey shares (generators, outages, loans, finance constraints) and Findex household figures.
  Not measured: energy, fuel, emissions or money saved by any offer. The offers are recommendations, matched by
  the stated rules below, from patterns in the data. A pilot would measure what they save."""
import json
import pandas as pd

ES = "Data/Raw/Finance/World Bank Indicators/Enterprise Surveys Long.csv"
e = pd.read_csv(ES)
# latest survey per country and indicator
e = e.sort_values("year").groupby(["iso3", "indicator_code"]).tail(1)
short = {
    "IC.FRM.FIN.FIN14": "firm_loan", "IC.FRM.FIN.FIN12": "firm_bank_invest", "IC.FRM.FIN.FIN16": "firm_finance_constraint",
    "IC.FRM.FIN.FIN21": "firm_loan_rejected", "IC.FRM.INFRA.IN9": "firm_generator", "IC.FRM.INFRA.IN10_C": "generator_power_share",
    "IC.FRM.INFRA.IN16": "firm_outages", "IC.FRM.INFRA.IN4_C": "outage_loss_pct_sales", "IC.FRM.INFRA.IN12": "firm_power_constraint",
    "IC.FRM.INFRA.IN17": "firm_water_shortage",
    "IC.FRM.CO2.ZS": "firm_co2_monitor", "IC.FRM.ENGM.ZS": "firm_energy_mgmt",   # Green Economy questions, surveys 2021 to 2025
}
e["key"] = e.indicator_code.map(short)
wide = e.pivot(index="iso3", columns="key", values="value")
years = e[e.indicator_code == "IC.FRM.INFRA.IN9"].set_index("iso3").year.rename("firm_survey_year")
wide = wide.join(years)
gyears = e[e.indicator_code == "IC.FRM.CO2.ZS"].set_index("iso3").year.rename("firm_green_year")
wide = wide.join(gyears)

def load(name):
    return pd.DataFrame(json.load(open(f"Dashboard/Data/{name}.json"))["rows"])

C = load("countries")[["country", "iso3", "income_group", "account", "unbanked_m", "adults_m", "priority", "confident_below"]]
E = load("entry")[["iso3", "best", "basis"]].rename(columns={"best": "entry_point", "basis": "entry_basis"})
P = load("pressure")[["iso3", "pressure", "quadrant"]]
R = load("readiness")[["iso3", "readiness", "group"]].rename(columns={"group": "readiness_group"})
d = C.merge(E, on="iso3", how="left").merge(P, on="iso3", how="left").merge(R, on="iso3", how="left").merge(wide, left_on="iso3", right_index=True, how="left")

# Firm energy and credit groups (thresholds stated, not tuned):
#   many firms on generators = at least 50% of firms own or share a generator
#   thin firm credit         = fewer than 25% of firms have a bank loan or line of credit
GEN, LOAN = 50.0, 25.0
def fgroup(r):
    if pd.isna(r.firm_generator) or pd.isna(r.firm_loan):
        return None
    g, l = r.firm_generator >= GEN, r.firm_loan < LOAN
    if g and l: return "Clean power finance first"
    if g: return "Upgrade power with existing lenders"
    if l: return "Open credit, keep it efficient"
    return "Efficiency and scale"
d["firm_group"] = d.apply(fgroup, axis=1)

# Matched green offers: plain rules, each tied to a measured pattern
HOUSEHOLD = {
    "Utility bill payments": "Pay-as-you-go solar or efficient appliances, paid like a bill",
    "Payments for farm produce": "Credit for climate-smart seeds and water-saving tools, repaid at harvest",
    "Small-business credit": "Small-business loans that come with an energy and waste check",
}
def firm_offer(r):
    if pd.isna(r.firm_generator):
        return None
    if r.firm_generator >= GEN:
        return "Solar and battery loans to replace generator power"
    if pd.notna(r.firm_power_constraint) and r.firm_power_constraint >= 30:
        return "Loans for clean backup power and energy-saving machines"
    if pd.notna(r.firm_water_shortage) and r.firm_water_shortage >= 20:
        return "Loans for water-saving and water-storage equipment"
    return "Loans for energy-saving machines and lighting"
INVESTOR = {
    "Reach with efficiency": "Inclusion capital tied to resource-saving products",
    "Greening opportunity": "Green loans and green savings for people who already bank",
    "Reach early, keep it light": "Light, low-energy digital accounts first",
    "Model market": "Back proven green products and scale them out",
}
d["household_offer"] = d.entry_point.map(HOUSEHOLD)
d["firm_offer"] = d.apply(firm_offer, axis=1)
d["investor_lens"] = d.quadrant.map(INVESTOR)

out_cols = ["country", "iso3", "income_group", "account", "unbanked_m", "priority", "confident_below", "entry_point", "entry_basis",
            "quadrant", "pressure", "readiness_group", "firm_survey_year", "firm_generator", "generator_power_share", "firm_outages",
            "outage_loss_pct_sales", "firm_power_constraint", "firm_water_shortage", "firm_loan", "firm_bank_invest",
            "firm_finance_constraint", "firm_loan_rejected", "firm_green_year", "firm_co2_monitor", "firm_energy_mgmt", "firm_group", "household_offer", "firm_offer", "investor_lens"]
g = d[out_cols].copy()
for c in g.select_dtypes("float").columns:
    g[c] = g[c].round(1)
g["firm_survey_year"] = g.firm_survey_year.astype("Int64")
g["firm_green_year"] = g.firm_green_year.astype("Int64")
rows = json.loads(g.to_json(orient="records"))

def save(name, rows, notes):
    json.dump({"rows": rows, "meta": notes}, open(f"Dashboard/Data/{name}.json", "w"), indent=1)

save("green", rows, [
    {"label": "Firm data", "value": "World Bank Enterprise Surveys, latest survey per country (years 2006 to 2020), via the World Bank API source 13. Firms monitoring CO2 and adopting energy management come from the newer Green Economy questions (surveys 2021 to 2025, World Development Indicators)."},
    {"label": "Groups", "value": f"Many firms on generators = {GEN:.0f}% or more of firms own or share one. Thin firm credit = under {LOAN:.0f}% of firms have a bank loan or line of credit."},
    {"label": "Offers", "value": "Recommendations matched by stated rules from measured patterns. Savings are not measured."},
])

has = d[d.firm_group.notna()]
order = ["Clean power finance first", "Upgrade power with existing lenders", "Open credit, keep it efficient", "Efficiency and scale"]
groups = []
for k in order:
    s = has[has.firm_group == k].sort_values("unbanked_m", ascending=False)
    groups.append({"group": k, "countries": int(len(s)), "unbanked_m": round(float(s.unbanked_m.sum()), 0),
                   "examples": ", ".join(s.country.head(4).str.replace(", Arab Rep.", "").str.replace("Russian Federation", "Russia"))})
save("green_groups", groups, [{"label": "Countries", "value": "Countries with both Findex 2025 and Enterprise Surveys generator and loan data."}])

inc = has.groupby("income_group")[["firm_generator", "firm_loan", "generator_power_share", "outage_loss_pct_sales"]].median().round(1)
inc_order = ["Low income", "Lower middle income", "Upper middle income", "High income"]
gr = d.groupby("income_group")[["firm_co2_monitor", "firm_energy_mgmt"]].median().round(1)
inc_rows = [{"income_group": k, "countries": int((has.income_group == k).sum()), **{c: float(inc.loc[k, c]) for c in inc.columns},
             "co2_monitor": float(gr.loc[k, "firm_co2_monitor"]), "energy_mgmt": float(gr.loc[k, "firm_energy_mgmt"]),
             "green_countries": int(d[d.income_group == k].firm_co2_monitor.notna().sum())} for k in inc_order]
save("green_income", inc_rows, [{"label": "Values", "value": "Median across countries in each income group, latest firm survey per country."}])
low = has[has.income_group.isin(["Low income", "Lower middle income"])]
high = has[has.income_group == "High income"]
cp = has[has.firm_group == "Clean power finance first"]
summary = {
    "countries_with_firm_data": int(len(has)),
    "firm_survey_year_min": int(has.firm_survey_year.min()), "firm_survey_year_max": int(has.firm_survey_year.max()),
    "median_generator_low_lmic": round(float(low.firm_generator.median()), 1),
    "median_generator_high": round(float(high.firm_generator.median()), 1),
    "median_loan_low_lmic": round(float(low.firm_loan.median()), 1),
    "median_loan_high": round(float(high.firm_loan.median()), 1),
    "median_generator_power_share_low_lmic": round(float(low.generator_power_share.median()), 1),
    "median_outage_loss_low_lmic": round(float(low.outage_loss_pct_sales.median()), 1),
    "clean_power_countries": int(len(cp)), "clean_power_unbanked_m": round(float(cp.unbanked_m.sum()), 0),
    "clean_power_priority": ", ".join(cp[cp.priority].country.str.replace(", Arab Rep.", "")),
    "rank_corr_generator_vs_firm_loan": round(float(has[["firm_generator", "firm_loan"]].corr(method="spearman").iloc[0, 1]), 2),
    "rank_corr_account_vs_firm_loan": round(float(has[["account", "firm_loan"]].corr(method="spearman").iloc[0, 1]), 2),
    "green_countries": int(d.firm_co2_monitor.notna().sum()),
    "green_survey_year_min": int(d.firm_green_year.min()), "green_survey_year_max": int(d.firm_green_year.max()),
    "median_co2_monitor_all": round(float(d.firm_co2_monitor.median()), 1),
    "median_co2_monitor_low_income": float(gr.loc["Low income", "firm_co2_monitor"]),
    "median_co2_monitor_high_income": float(gr.loc["High income", "firm_co2_monitor"]),
    "median_energy_mgmt_all": round(float(d.firm_energy_mgmt.median()), 1),
    "median_energy_mgmt_low_income": float(gr.loc["Low income", "firm_energy_mgmt"]),
    "median_energy_mgmt_high_income": float(gr.loc["High income", "firm_energy_mgmt"]),
    "household_offers": {k: int(v) for k, v in d.household_offer.value_counts().items()},
    "firm_offers": {k: int(v) for k, v in d.firm_offer.value_counts().items()},
}
save("green_summary", [summary], [{"label": "Low and lower middle income", "value": "Medians across countries in those two World Bank income groups."}])
pd.DataFrame([{k: v for k, v in summary.items() if not isinstance(v, dict)}]).T.to_csv("Analysis/Results/Green Finance Summary.csv", header=["value"])
print(json.dumps(summary, indent=1))
print(inc.to_string())
print(pd.DataFrame(groups).to_string(index=False))
