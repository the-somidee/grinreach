"""Downloads the nine World Bank indicators used as model features and writes them in long format.
Run from the submission folder: python3 "Analysis/Fetch World Bank Indicators.py" [output csv]
Default output: Data/Raw/Finance/World Bank Indicators/World Bank Indicators Long.csv
Source: World Bank Open Data API (https://api.worldbank.org/v2), years 2010 to 2024, all countries and regional aggregates.
The World Bank updates these series, so a fresh download can differ slightly from the file used for the results."""
import sys, json, csv, time, urllib.request, urllib.error

INDICATORS = {
    "EN.GHG.CO2.PC.CE.AR5": "CO2 emissions per capita (t)",
    "EN.ATM.PM25.MC.M3": "PM2.5 air pollution",
    "AG.LND.AGRI.ZS": "Agricultural land (% of land area)",
    "EG.ELC.ACCS.ZS": "Access to electricity (% of population)",
    "EG.FEC.RNEW.ZS": "Renewable energy share (% of final energy)",
    "NY.GDP.PCAP.PP.CD": "GDP per capita PPP (current intl $)",
    "SP.URB.TOTL.IN.ZS": "Urban population (%)",
    "IT.NET.USER.ZS": "Internet users (%)",
    "SE.ADT.LITR.ZS": "Adult literacy rate (%)",
}
out_path = sys.argv[1] if len(sys.argv) > 1 else "Data/Raw/Finance/World Bank Indicators/World Bank Indicators Long.csv"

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
for code, name in INDICATORS.items():
    page = 1
    while True:
        meta, data = get(f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=2010:2024&page={page}")
        for d in data or []:
            if d["value"] is not None:
                rows.append([d["countryiso3code"], d["country"]["value"], d["date"], code, name, d["value"]])
        if page >= meta["pages"]:
            break
        page += 1
    print(code, "rows so far:", len(rows))

with open(out_path, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["iso3", "country", "year", "indicator_code", "indicator_name", "value"])
    w.writerows(rows)
print("Wrote", len(rows), "rows to", out_path)
