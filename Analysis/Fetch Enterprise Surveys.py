"""Downloads World Bank Enterprise Surveys indicators (firm surveys, country level) and writes them in long format.
Run from the submission folder: python3 "Analysis/Fetch Enterprise Surveys.py" [output csv]
Default output: Data/Raw/Finance/World Bank Indicators/Enterprise Surveys Long.csv
Source: World Bank Open Data API, source 13 "Enterprise Surveys" (https://api.worldbank.org/v2/sources/13), plus the two
Green Economy items IC.FRM.CO2.ZS and IC.FRM.ENGM.ZS from World Development Indicators.
Each country's survey year differs (one survey every few years), so every value keeps its own year.
These are firm answers aggregated to country level: they say what is common among firms, not about any one firm."""
import sys, json, csv, time, urllib.request, urllib.error

INDICATORS = {
    # finance for business growth
    "IC.FRM.FIN.FIN14": "Firms with a bank loan or line of credit (%)",
    "IC.FRM.FIN.FIN12": "Firms using banks to finance investment (%)",
    "IC.FRM.FIN.FIN16": "Firms identifying access to finance as a major constraint (%)",
    "IC.FRM.FIN.FIN21": "Firms whose recent loan application was rejected (%)",
    # energy and water: resource use in production
    "IC.FRM.INFRA.IN9": "Firms owning or sharing a generator (%)",
    "IC.FRM.INFRA.IN10_C": "Electricity from a generator, among firms that use one (%)",
    "IC.FRM.INFRA.IN16": "Firms experiencing electrical outages (%)",
    "IC.FRM.INFRA.IN4_C": "Losses due to electrical outages, among firms with outages (% of annual sales)",
    "IC.FRM.INFRA.IN12": "Firms identifying electricity as a major constraint (%)",
    "IC.FRM.INFRA.IN17": "Firms experiencing water insufficiencies (%)",
}
# Firm survey items from the newer Green Economy questions. The World Bank publishes these in World Development
# Indicators (not in source 13), so they are fetched without the source filter. Surveys 2021 to 2025.
GREEN = {
    "IC.FRM.CO2.ZS": "Firms monitoring own CO2 emissions (% of firms)",
    "IC.FRM.ENGM.ZS": "Firms adopting energy management measures to reduce emissions (% of firms)",
}
out_path = sys.argv[1] if len(sys.argv) > 1 else "Data/Raw/Finance/World Bank Indicators/Enterprise Surveys Long.csv"

def get(url):
    # The API rate-limits (HTTP 429) and sometimes returns 5xx: wait and retry
    for attempt in range(1, 8):
        try:
            time.sleep(1)
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 7:
                raise
            time.sleep(10 * attempt)

rows = []
for code, name in list(INDICATORS.items()) + list(GREEN.items()):
    page = 1
    while True:
        res = get(f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json{'' if code in GREEN else '&source=13'}&per_page=20000&date=2006:2025&page={page}")
        meta, data = res[0], (res[1] if len(res) > 1 else [])
        for d in data or []:
            if d["value"] is not None and d["countryiso3code"]:
                rows.append([d["countryiso3code"], d["country"]["value"], d["date"], code, name, d["value"]])
        if page >= meta["pages"]:
            break
        page += 1
    print(code, "rows so far:", len(rows))

rows.sort(key=lambda r: (r[3], r[0], r[2]))
with open(out_path, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["iso3", "country", "year", "indicator_code", "indicator_name", "value"])
    w.writerows(rows)
print("Wrote", len(rows), "rows to", out_path)
