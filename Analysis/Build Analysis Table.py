"""Builds the clean analysis table: Findex 2025 (country x year x segment) joined to World Bank indicators.
Run: python3 "Analysis/Build Analysis Table.py"  (from the submission folder)
Writes Data/Clean/Analysis Table.csv and Data/Clean/Cleaning Log.csv"""
import pandas as pd, numpy as np
RAW="Data/Raw/Finance/"
log=[]
f=pd.read_csv(RAW+"GlobalFindexDatabase2025.csv",encoding="utf-8-sig",low_memory=False)
n0=len(f)
keep=["countrynewwb","codewb","year","pop_adult","regionwb24_hi","incomegroupwb24","group","group2",
      "account_t_d","fiaccount_t_d","mobileaccount_t_d","borrow_any_t_d","fin30","fin42","fin22e","fin44","dig_acc",
      "g20_any","fin22a_22a1_22g_d","fin17a_17a1_d"]
f=f[keep].rename(columns={"countrynewwb":"country","codewb":"iso3","regionwb24_hi":"region","incomegroupwb24":"income_group",
    "account_t_d":"account","fiaccount_t_d":"bank_account","mobileaccount_t_d":"mobile_money","borrow_any_t_d":"borrowed_any",
    "fin30":"utility_payment","fin42":"farm_payment","fin22e":"business_borrowing","fin44":"weather_info","dig_acc":"digital_account",
    "g20_any":"digital_payment","fin22a_22a1_22g_d":"formal_borrowing","fin17a_17a1_d":"formal_savings"})
log.append(("Kept 20 of 438 columns used in the analysis",n0,"Reduced width, all others unused"))
before=len(f); f=f[f.group.notna()&f.group2.notna()]; log.append(("Dropped rows with no group label",before-len(f),"Cannot be assigned to a segment"))
before=len(f); f=f[f.year!=2022]; log.append(("Dropped survey year 2022 (only 16 economies)",before-len(f),"Too thin to compare; 2021 and 2024 cover the same period better"))
for c in ["account","bank_account","mobile_money","borrowed_any","utility_payment","farm_payment","business_borrowing","weather_info","digital_account","digital_payment","formal_borrowing","formal_savings"]:
    f[c]=(f[c]*100).round(2)
log.append(("Converted shares from 0-1 to percent","all rows","Easier to read"))
dups=int(f.duplicated(["iso3","year","group","group2"]).sum()); log.append(("Duplicate country-year-segment rows",dups,"None to remove" if dups==0 else "Review"))
# World Bank indicators: nearest year within 2 years of the survey year, per country
wb=pd.read_csv(RAW+"World Bank Indicators/World Bank Indicators Long.csv")
wide=wb.pivot_table(index=["iso3","year"],columns="indicator_code",values="value").reset_index()
names={"EN.GHG.CO2.PC.CE.AR5":"co2_per_capita","EN.ATM.PM25.MC.M3":"pm25","AG.LND.AGRI.ZS":"farmland_pct","EG.ELC.ACCS.ZS":"electricity_access",
       "EG.FEC.RNEW.ZS":"renewable_share","NY.GDP.PCAP.PP.CD":"gdp_per_capita_ppp","SP.URB.TOTL.IN.ZS":"urban_pct","IT.NET.USER.ZS":"internet_users","SE.ADT.LITR.ZS":"literacy"}
wide=wide.rename(columns=names)
ind=list(names.values())
rows=[]
for iso,g in wide.groupby("iso3"):
    g=g.set_index("year").sort_index()
    for y in sorted(f.year.unique()):
        r={"iso3":iso,"year":y}
        for c in ind:
            s=g[c].dropna()
            if len(s):
                near=s.index[np.argmin(np.abs(s.index-y))]
                r[c]=s[near] if abs(near-y)<=2 else np.nan
            else: r[c]=np.nan
        rows.append(r)
wbn=pd.DataFrame(rows)
m=f.merge(wbn,on=["iso3","year"],how="left")
matched=m.gdp_per_capita_ppp.notna().mean()
log.append(("Joined World Bank indicators (nearest year within 2 years)",f"{matched:.0%} of rows have GDP per person","Missing values left blank, not filled"))
for c in ind: log.append((f"Missing after join: {c}",f"{m[c].isna().mean():.0%} of rows","Left blank; models handle missing values"))
m.to_csv("Data/Clean/Analysis Table.csv",index=False)
pd.DataFrame(log,columns=["issue_or_step","rows_affected","how_handled"]).to_csv("Data/Clean/Cleaning Log.csv",index=False)
print(m.shape, "economies:",m.iso3.nunique(), "years:",sorted(m.year.unique()))
print(m.groupby("year").iso3.nunique().to_dict())
print(pd.DataFrame(log,columns=["step","rows","how"]).to_string(index=False))
