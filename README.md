# GrinReach

**Find the people finance forgot.** A tool and analysis for impact investors and the fintechs they fund, built for the 10Alytics Global Data Hackathon 2026 (Finance track, SDG 12: Responsible Consumption and Production).

- **Live tool:** https://grinreach.thesomidee.com/hackathonoverview (a five-act story, then the dashboard and method). Platform page: https://grinreach.thesomidee.com/home
- **Team:** Team 208. Oluwasomidotun Olukehinde, Ibrahim Yusuf and Luis Njogu W.
- **Question it answers:** where is capital and outreach best spent to widen access to formal finance, while rewarding resource-smart practice and watching emissions?

## What it found

All figures come from the World Bank Global Findex 2025 (survey year 2024) and World Bank indicators. Every number traces to a table in `Dashboard/Data/` or a file in `Analysis/Results/`.

- About **78% of adults** in 141 economies hold an account, which leaves about **1.27 billion adults** without one (an estimate: adult population times the share without an account).
- A tested model predicts account ownership within **8.8 points** on average for 2024 (a group average misses by 21.3), and within 11.4 points for countries it never saw. Its 90% prediction range is wide, about 26 points either way.
- It flags **12 priority countries** holding **484 million** adults without an account. **5 are confirmed** below the model's range (Pakistan, Egypt, Algeria, Madagascar, Niger, 204 million people). The other 7 are a watch list.
- At person level (144,090 adults, 140 economies), contacting the 20% most likely to have no account reaches **43.7%** of everyone without one.
- **24.5 million** farm sellers with no account already use a phone or the internet for farming information, a proxy for resource-smart practice.
- **295 million** adults without an account were hit by severe weather in the past three years.
- Across 136 countries, account growth from 2017 to 2024 has moved with rising emissions. That is why access is paired with resource-saving offers.
- **Part two, using less:** in low income countries 56 in 100 firms own a generator and only 13 in 100 have a bank loan (high income: 13 and 45). 264 million adults with no account live in 16 countries where firms run on generators with thin credit. Each country gets a matched green offer: pay-as-you-go solar paid like a bill, climate-smart farm credit, or solar and battery loans for firms (World Bank Enterprise Surveys).

Read the limits in `Report/Impact Assessment.md`. No waste, energy or emissions reduction is claimed, because the data holds none. A pilot would measure it.

## What is in this repository

| Folder | Contents |
|---|---|
| `Analysis/` | Python scripts, one per step, `Results/` with the tables they write, and `Model/` with the trained model and its model card |
| `Data/Clean/` | `Analysis Table.csv` (the cleaned, joined table) and `Cleaning Log.csv` (every step and the rows it affected) |
| `Data/Raw/Finance/` | World Bank indicators used as model features (see "Data and sources" for the Findex files) |
| `Dashboard/Data/` | The small JSON tables behind the dashboard |
| `Dashboard/Site/` | The dashboard: `src/app.html` is the source, `index.html` the standalone page, `Website Page.html` the public version used on the website |
| `Report/` | `Impact Assessment` (Markdown, Word and PDF): metrics, baselines, assumptions and what-ifs |
| `Backend/` | A working back end: business sign-up form, scoring pipeline, operations admin, database tables and tests. See `Backend/README.md` |

## A working system, not only a dashboard

`Backend/` shows how this would run in real life: businesses register through a form, the server checks, enriches and screens each one with transparent rules, and a person reviews them in an operations desk. Try it with no sign-in and no real data: the [sign-up form](https://grinreach.thesomidee.com/register/?demo=1) and the [operations desk](https://grinreach.thesomidee.com/admin/?demo=1). It is the instrument a pilot needs for the metrics the Impact Assessment says are not measured yet. Read `Backend/README.md`.

## The pilot

The pilot is **proposed, not yet run**. What exists today is the tool it would run on and a calculator that shows how a result would read:

- On the live tool, Act 5 of the story is a **pilot lab**: enter a business's fuel use, spend and outage hours before an offer, enter them again after, and see litres, money and estimated CO2 saved, labelled as checked against a bill or meter or not. It uses only the numbers you type. `Backend/Source/pilot.js` holds the sum (tested in `Backend/Tests/core.test.mjs`). The carbon figure uses 2.68 kg of CO2 per litre of diesel, a commonly published factor to be cited and confirmed before any real result is reported.
- The sign-up form records the baseline (power sources, generator share, outage hours, fuel litres, energy spend) with consent. The operations desk reviews and moves each business through stages, and has a **pilot follow-up** form: some months later it records fuel, spend and outage hours again, whether the offer was taken up and whether the figures were checked against a bill or meter. The desk compares them with the baseline and totals the litres, money and estimated CO2 saved, keeping checked and reported figures apart (table `rf_followups`, route `/api/rf/admin/followup`, tested).
- The plan (partner, groups, before and after measures, safeguards, what is missing) is in `Report/Impact Assessment.md`, section 8. Switching on real sign-ups needs a reviewed privacy notice.

## Deployment

The dashboard is one self-contained HTML file with no server and no build tools.

- **Run it locally:** open `Dashboard/Site/index.html` in a browser.
- **Host it:** copy `Dashboard/Site/Website Page.html` to any static host as `index.html`. It is served at the address above from the author's website (static files on Cloudflare). The public version leaves out the organiser's name and carries a `noindex` tag.
- **Rebuild it** after changing `src/app.html` or any table in `Dashboard/Data/`: run `python3 "Analysis/Build Site.py"` from the repository root.

## Rebuild the analysis

Tested with Python 3.13, pandas 3.0.5, numpy 2.5.3, scikit-learn 1.9.1 and scipy 1.18.1. The whole run takes about three minutes on a 4-core machine.

```bash
pip install -r requirements.txt
```

Run every command from the repository root, in this order. Each step reads the files the earlier steps wrote.

```bash
python3 "Analysis/Build Analysis Table.py"
python3 "Analysis/Model.py"
python3 "Analysis/Save Model.py"
python3 "Analysis/Model Upgrade.py"
python3 "Analysis/Sustainability.py"
python3 "Analysis/Environment Controls.py"
python3 "Analysis/Innovation Tables.py"
python3 "Analysis/Build Dashboard Data.py"
python3 "Analysis/Green Finance.py"
python3 "Analysis/Build Backend Context.py"
python3 "Analysis/Impact Assessment Numbers.py"
python3 "Analysis/Build Site.py"
python3 "Analysis/Build Backend.py"
```

**Trained model:** `Analysis/Model/Account Ownership Model.joblib` is the chosen gradient boosting model, trained on every year and country, ready to load with `joblib.load` (same scikit-learn version). `Model Card.json` lists its inputs, its tested accuracy and its limits. `Save Model.py` rebuilds both.

**Word and PDF copies of the Impact Assessment:** `python3 "Analysis/Build Report Files.py"` rebuilds them from the Markdown source. It needs pandoc, LibreOffice and python-docx, which the analysis itself does not.

**Quick path:** `Data/Clean/Analysis Table.csv` is included, so you can start at `Model.py`. Step 1 needs the raw Findex file (see below).

**Checked:** a clean copy of this repository, run through every step, reproduced every committed table and result file exactly (50 files identical, retested 28 Nov with the green step).

**What you cannot rebuild without the restricted data:** `Analysis/Person Level.py` and `Analysis/Sustainable Potential.py` use the Findex person-level microdata (144,090 adults). The World Bank's terms do not allow it to be redistributed, so it is not here. Download it yourself from the [Microdata Library](https://microdata.worldbank.org/index.php/catalog/7860) (free account, accept the terms), then run `python3 "Analysis/Person Level.py" <path to the csv>` and the same for `Sustainable Potential.py`. Their results are committed as aggregate tables only.

## Data and sources

| Data | Used for | Where to get it |
|---|---|---|
| Global Findex Database 2025, country-level file (World Bank): 8,577 rows, 174 economies, 2011 to 2024 | Account ownership and related measures by country and group | [World Bank Findex download page](https://www.worldbank.org/en/publication/globalfindex/download-data). Save the CSV as `Data/Raw/Finance/GlobalFindexDatabase2025.csv` to run step 1 |
| World Bank Enterprise Surveys (firm surveys, country level, latest survey per country 2007 to 2020): generators, outages, water shortages, firm loans. Plus two Green Economy items from World Development Indicators (surveys 2021 to 2025): firms monitoring their own CO2 (IC.FRM.CO2.ZS) and firms adopting energy management measures (IC.FRM.ENGM.ZS) | Part two: green offers for firms and investors | Included in `Data/Raw/Finance/World Bank Indicators/Enterprise Surveys Long.csv`. `python3 "Analysis/Fetch Enterprise Surveys.py"` downloads it again from the World Bank API (source 13) |
| Global Findex 2025, person-level microdata (World Bank) | Person-level model, farm sellers, climate exposure | [Microdata Library](https://microdata.worldbank.org/index.php/catalog/7860). Not redistributed |
| World Bank Open Data indicators (CO2 per person, PM2.5, farmland share, electricity access, renewable share, GDP per person PPP, urban share, internet use, adult literacy) | Model features and the environmental screen | Included in `Data/Raw/Finance/World Bank Indicators/`. `python3 "Analysis/Fetch World Bank Indicators.py"` downloads them again from the World Bank API (the same 30,402 rows) |

Please cite the World Bank Global Findex Database 2025 and World Bank Open Data when you reuse these results.

## Method in brief

- **Target:** the share of adults with an account, for all adults and for groups (gender, age, education, work status, income, urban or rural). Digital payments and formal borrowing are used as extra targets in the environmental test.
- **Features:** group, region, income group and World Bank indicators. Other access measures are left out so the model is not handed the answer.
- **Models compared:** linear, random forest, extra trees, gradient boosting (default and tuned) and an average. Gradient boosting was kept.
- **Testing:** train on 2011 to 2021 and predict 2024, and hold out whole countries (5-fold). Tuning used only years before 2024.
- **Prediction range:** split-conformal 90% range, held 96% of 2024 results.
- **Person level:** gradient boosting on 144,090 adults, tested on whole economies the model never saw (AUC 0.81 with country context).
- **Environment and inclusion:** controlled regressions with ranges from bootstrapping over countries. Results are associations, not causes.

## Limits

- Country-level data for predictions, so it describes places and groups, not individual firms. Firm data are country-level survey shares (generators, loans, CO2 monitoring, energy management). No firm-level energy use or emissions data was available, which is why the pilot below measures it.
- Resource-smart practice is a proxy (phone or internet use for farming information). Resource efficiency was not measured.
- Survey samples are about 1,000 adults per country, so some country-level person figures rest on few respondents. The tables show how many.
- The prediction range is wide. Only 5 of the 12 priority countries are confirmed.

## Licence

Code: MIT, see `LICENSE`. The data come from the World Bank under their own terms (see "Data and sources"); the Findex microdata is not redistributed.
