# GrinReach: Impact Assessment

**Finance track, 10Alytics Global Data Hackathon 2026 | SDG 12: Responsible Consumption and Production**
Prepared by the GrinReach team: Oluwasomidotun Olukehinde, Ibrahim Yusuf and Luis Njogu W. | 28 November 2026 | Live tool: https://grinreach.thesomidee.com/hackathonoverview

---

## 1. How to read this assessment

Every number below is one of three kinds. Each row says which.

| Kind | What it means | Example |
|---|---|---|
| **Measured** | Taken straight from the surveys we analysed | 295 million adults hit by severe weather have no account |
| **Arithmetic** | A measured number multiplied by a stated assumption | If 10% of a measured group gained an account, that is 2.5 million people |
| **Not measured** | We have no data. We say so and do not estimate it | Energy use, waste or emissions of any financial product or firm |

Arithmetic rows are what-ifs, not forecasts. All of them are computed by `Analysis/Impact Assessment Numbers.py` and listed, with the rule that produced each one, in `Analysis/Results/Impact Assessment Numbers.csv`.

**The honest headline:** GrinReach can show who is left out of formal finance, where reaching them is cheapest and most useful, and which of them already show resource-smart practice. It cannot yet show a reduction in waste or emissions, because no waste, energy or emissions data sits behind it. Section 5 explains what would be needed.

## 2. What the project changes

**Who it serves:** impact investors, green funds and the fintechs they fund, deciding where to put limited capital and outreach.

**Problem it addresses:** about 1.24 billion adults in 140 economies have no account (person-level survey, 2024). Outreach and capital are limited, and today they are often spread thinly or sent where the need is only assumed.

**How the impact is meant to happen**

1. **Where:** GrinReach ranks 141 economies by exclusion, readiness (internet and electricity), environmental pressure and climate exposure.
2. **Who:** it ranks which adults are most likely to have no account, so outreach goes to them first.
3. **What first:** it shows the payment most common in each country (farm produce, utility bills or small-business credit) as the likeliest first use.
4. **What green offer (part two of the question):** it matches each country with an offer that uses less: pay-as-you-go solar or efficient appliances where utility bills lead, credit for climate-smart seeds and water-saving tools where farm sales lead, and solar and battery loans for firms where many run on generators (World Bank Enterprise Surveys).
5. **Result:** less outreach effort wasted, green offers bundled with new accounts, more resource-smart producers reached, more people with a financial cushion when severe weather hits, and a check on whether growth in access is pushing emissions up.

**How this links to SDG 12.** Resource optimisation and operational impact: spend outreach effort where it works (metric O1). Responsible production: reach farmers who already use information to farm smarter (S1). Resilience of producers and households to climate shocks (C1 to C3). A guard against growth that raises emissions (E2). It also supports SDG 8 (access to finance) and SDG 13 (climate action).

## 3. Metrics, with today's baseline

The metrics fall into five groups: **R** reach (social and economic impact: who gains access), **O** operational impact (resource optimisation: effort and cost per adult reached), **S** sustainable potential, **C** climate resilience, **E** environment and **G** green offers (responsible consumption, resource-efficient production and sustainable investment).

Baselines are measured values from public data. **Targets are not set here:** a fund or fintech should set them after its own baseline, and we do not invent them.

| ID | Metric | Baseline today | Source | How to track it |
|---|---|---|---|---|
| **R1** | Adults without an account in priority markets | 484.2 million across 12 countries. 204.0 million across the 5 confirmed ones (Pakistan, Egypt, Algeria, Madagascar, Niger) | Global Findex 2025 and model | Re-run the screen on each new survey |
| **R2** | Share of unbanked adults reached by contacting the top-ranked 20% | 43.7% (a lift of 2.2 times) | Person-level survey, economies held out | Compare contacted against converted in a pilot |
| **R3** | Account ownership in a target country | Nigeria: 63.3%, 49.0 million adults without an account | Global Findex 2025 | Annual survey or fintech's own data |
| **O1** | Operational: outreach effort avoided against random contact, for the same reach | 40% to 59% fewer contacts, depending on how many are contacted (Table A) | Arithmetic on R2 | Cost per adult reached, targeted against untargeted |
| **O2** | Operational: cost per adult reached | **Not measured** (no cost data) | Pilot | Pilot records |
| **S1** | Resource-smart adults with no account (farm sellers who use a phone or the internet for weather, pest or farming information) | 24.5 million, which is 16% of the 154.8 million unbanked farm sellers in 90 economies | Person-level survey | Count of such adults onboarded |
| **S2** | Share of capital or credit going to resource-smart producers | **Not measured** | Fund portfolio data | Portfolio tagging |
| **C1** | Adults hit by severe weather who have no account | 295 million (27% of the 1.1 billion hit in the past three years, 98 economies) | Person-level survey | Re-run on new survey |
| **C2** | Adults hit by severe weather who could not find emergency money in 30 days | 8.2% with no account, 4.0% with one | Person-level survey | Pilot follow-up survey |
| **C3** | Account holders hit by severe weather who could not use their account | 28.5% | Person-level survey | Uptime and usage logs of the fintech |
| **E1** | Adults without an account in high-pressure countries (pressure score 50 or more) | 673 million in "Reach with efficiency" (45 countries), 333 million in "Greening opportunity" (23 countries) | Findex and World Bank indicators | Re-run the screen |
| **E2** | Watch item: emissions growth alongside account growth, 2017 to 2024 | +1.7 points of account growth per +10% CO2 per person (+1.2 after controlling for income and internet growth) | Country data, 136 countries | Track a portfolio's energy and emissions next to inclusion |
| **E3** | Energy use, waste or emissions of the financed activity or the programme | **Not measured** | Fund or fintech data | See section 5 |
| **G1** | Firms owning or sharing a generator (resource use in production) | 56.2% median in low income countries (16), 12.9% in high income (21). Nigeria 70.7% (2014) | Enterprise Surveys | Share of a fintech's firm customers moved to solar or battery power |
| **G2** | Firms with a bank loan or line of credit (finance for business growth) | 13.2% median in low income countries, 44.6% in high income. Nigeria 11.4% | Enterprise Surveys | Firm loans made, by purpose |
| **G3** | Adults without an account in "clean power finance first" countries (half or more of firms own a generator and under a quarter have a loan) | 264 million in 16 countries, including Pakistan, Nigeria, Congo, Dem. Rep., Iraq | Findex and Enterprise Surveys | Re-run on each new survey |
| **G4** | Share of new accounts or loans bundled with a resource-saving offer | **Not measured** | Pilot | Operations desk: registered businesses with an offer matched, and how many reach "offer made" or "funded" |
| **G5** | Fuel, electricity or water saved, and emissions avoided, by the green offers | **Not measured** | Pilot with metering or bills | Before and after readings, against a comparison group. The "before" fuel litres and spend are recorded at registration |
| **G6** | Firms monitoring their own CO2, and firms adopting energy management measures (do firms track what they emit?) | CO2 monitoring: 10.7% median in low income countries, 13.7% in high income. Energy management: 21.9% in low income, 50.6% in high income (127 economies, surveys 2022 to 2025) | Enterprise Surveys, Green Economy questions | Share of a fintech's firm customers that record their fuel use and adopt energy-saving measures |

## 4. Estimated impact (what-ifs)

Do not add these tables together. Each stands alone.

**Table A: outreach effort avoided (O1).** Assumption A1: contacting people at random would reach a share of the unbanked equal to the share contacted.

| Contact the top-ranked | Reaches this share of the unbanked (measured) | Contacts avoided against random for the same reach |
|---|---|---|
| 10% | 24.2% | 59% |
| 20% | 43.7% | 54% |
| 30% | 59.7% | 50% |
| 50% | 83.6% | 40% |

**Table B: resource-smart unbanked farm sellers (S1).** The group is 24.5 million (measured). The percentages are what-ifs.

| If this share gains an account | People |
|---|---|
| 5% | 1.2 million |
| 10% | 2.5 million |
| 25% | 6.1 million |

**Table C: resilience ceiling (C1 and C2).** Among the 295 million adults hit by severe weather who have no account, 8.2% could not find emergency money in 30 days. Account holders in the same survey had an adjusted odds ratio of 0.54 (95% range 0.46 to 0.64) after controls for gender, age, schooling, income, workforce, rural or urban and country. **If** that association were fully causal, the shortfall would fall from 8.2% to about 4.6% (4.0% to 5.4% across the range). That is **10.6 million** fewer adults unable to find emergency money (range 8.2 to 12.6 million). This is a ceiling, not a forecast: people with accounts differ in ways the controls cannot fully remove.

**Table D: a Nigeria example (R3).** The model links +10 points of internet use to +1.1 points of account ownership. On Nigeria's 133.3 million adults that is about **1.5 million** more adults with an account. This is an association from a model that never saw Nigeria in training, not a cause.

## 5. Environmental benefit: what we can and cannot say

**What we measured**

- Farm sellers with an account use a phone or the internet for farming information more often: 42.3% against 18.4% (odds ratio 2.66, range 2.39 to 2.99, 13,670 farm sellers in 89 economies, same controls as above). This is a proxy for resource-smart practice, not a measure of resource efficiency.
- Adding five environmental indicators to the prediction model lowered its average miss by 0.2 to 1.7 points on three measures. This probably reflects development level, not a direct effect.

**What we did not measure.** We have no data on waste, energy or emissions for any firm, programme or financial product. **We therefore claim no reduction in any of them.** We expect, but have not tested, that better information for farmers and fewer cash trips for payments could cut waste and travel. Those are hypotheses.

**A risk we found.** Over 2017 to 2024, account growth has moved with rising emissions. The finding is correlational and country-level, but it is the reason E2 is a watch item: inclusion that is not designed with efficiency in mind has so far come with more emissions, not fewer.

**Firm evidence added on 28 November.** The World Bank Enterprise Surveys (latest survey per country, 2007 to 2020, 110 countries matched to Findex) show where production wastes fuel and lacks credit. In low income countries the median share of firms owning a generator is 56.2%, firms that use one get 28.7% of their power from it, outages cost firms that have them 7.5% of sales, and only 13.2% of firms have a bank loan. Across countries, more generators go with fewer firm loans (rank correlation -0.39). This is real evidence of where resource-efficient production needs finance. It is still not a measure of what any loan would save, and the surveys cover formal firms, some of them several years ago.

**What would close the gap.** To measure environmental benefit a user still needs data on the borrowers or customers a fund reaches: fuel, electricity and water use before and after. The Enterprise Surveys also publish newer green-economy indicators (such as energy management practices) on their own website, but not through the World Bank API we could use, so they are not in the project.

## 6. Assumptions

| ID | Assumption | Why we made it | How to test it |
|---|---|---|---|
| A1 | Random outreach reaches a share of the unbanked equal to the share contacted | The simplest fair baseline | Run a random sample in a pilot |
| A2 | Phone or internet use for farming information is a proxy for resource-smart practice | It is the only resource-related behaviour in the survey | Check against firm or farm data |
| A3 | A survey of about 1,000 adults per country is representative | It is how the survey is built | Check confidence ranges. Some cells rest on few people (South Asia farm sellers: 24 respondents) |
| A4 | Associations are not causes | Observational data, not an experiment | A pilot with a comparison group |
| A5 | Country-level environmental indicators describe the people in that country | No individual-level environment data | Replace with local data where available |
| A6 | The percentages in Tables B and C are what-ifs | We have no data on uptake | Replace with pilot results |
| A7 | "Adults without an account" = adult population x (1 - account share) | Survey shares applied to population figures | Compare with each country's own account counts |

## 7. Risks and limits

- The model's 90% prediction range is wide, about 26 points either way. Only 5 of the 12 priority countries are **confirmed** (actual below the low end of the range). The other 7 are a watch list.
- The model is country-level and modest: it misses by 8.8 points on 2024 and 11.4 on countries it never saw. It beats a segment average (21.3 points) but not a benchmark that already knows each country's last value (6.1 points). Its value is for countries without history.
- Self-reported survey answers. Different countries are surveyed in different ways.
- Opening an account is not the same as using it. 28.5% of account holders hit by severe weather could not use theirs. Tables B and C count people reaching an account and do not allow for those who stop using it, nor for cost or time.
- No firm-level evidence, as explained in section 5.

## 8. Measuring the real impact next

1. **Now (done):** public-data baseline for R1, R2, R3, S1, C1 to C3, E1 and E2.
2. **Pilot with one fund or fintech:** record cost per contact, conversion, activation and usage (O2, C3), and tag borrowers as resource-smart or not (S2). Include a random comparison group to test A1 and A4.
3. **Firm-level layer:** add energy, waste and resource indicators for the financed firms (E3) and report them next to inclusion, so the watch item E2 can be answered.
4. **Collect it in a working system (built 28 Nov):** the GrinReach back end (`Backend/`) is the instrument for steps 2 and 3. Businesses register through a form with consent; the server checks each record, matches it to country data, scores it with transparent starting rules and recommends a green offer; a person reviews it in an operations desk and moves it through stages (screened, in review, contacted, offer made, funded, declined or closed), with a full history. Each record keeps the **fuel litres and spend the business reported at registration**, which is the "before" reading for G5, and the stage counts give G4. It is a screening aid, not a credit decision, and its fuel figures are self-reported until checked against bills. It has been tested against a copy of the database and on real Postgres, but not yet against a live project.
5. **Pilot plan (proposed, not yet run):**
   - **Partner:** one fintech, lender or solar provider that already serves small firms.
   - **Groups:** businesses offered a resource-saving product, and a comparison group of similar businesses that are not.
   - **Before:** at registration, record power sources, generator share, outage hours, monthly fuel litres and energy spend (the form already does this), checked against a bill or meter reading.
   - **After:** ask the same questions at 3 and 6 months. The operations desk has a follow-up form for this (built 29 Nov): it records fuel, spend and outage hours again, whether the offer was taken up and whether the figures were checked against a bill or meter, and compares them with the baseline.
   - **Results:** litres of fuel, money and estimated CO2 avoided per business, against the comparison group. CO2 would come from litres using a published fuel emission factor, cited when used.
   - **Safeguards:** written consent, a privacy notice and no sharing of personal details. Real sign-ups stay switched off until these are reviewed.
   - **What exists today:** the form, scoring rules, operations desk with the follow-up step, and database design. **What is missing:** a partner and the reviewed consent text.


Suggested owners: the investment lead (R1, R3, S2), the partnerships lead (R2, O1), the product lead (C3, O2) and the impact lead (S1, C1, C2, E1 to E3).

## 9. Sources

- **Global Findex Database 2025**, World Bank: country-level file (174 economies, 2011 to 2024) and person-level microdata (144,090 adults in 140 economies, 2024). The microdata is used under the World Bank's terms: only aggregate results are published and the file is not redistributed.
- **World Bank Enterprise Surveys** (World Bank API, source 13): firms owning a generator, share of power from a generator, outages and their losses, water shortages, firms with a bank loan, firms using banks for investment, finance as a constraint. Latest survey per country. Fetched by `Analysis/Fetch Enterprise Surveys.py`; combined in `Analysis/Green Finance.py`.
- **World Bank Open Data indicators:** CO2 per person, PM2.5, farmland share, electricity access, renewable share, GDP per person (PPP), urban share, internet use, literacy. Joined by country and year, using the nearest year within 2 years.
- **Code and tables:** `submission/Analysis/` and `submission/Dashboard/Data/` in the project repository. This document's numbers come from `Impact Assessment Numbers.py`.
