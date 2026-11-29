"""Tables for the three add-ons. Run from the submission folder: python3 "Analysis/Innovation Tables.py"
1. Launch readiness: how many people are left out against how ready a country is to be reached digitally (internet use and electricity access, country-level).
2. Entry points: for the poorest 40% of adults, which everyday payment is unusually common in each country (farm produce payments, utility bills, small-business credit).
3. What-if: model-based scenarios for internet use and electricity access. Association, not cause. Each country is predicted by a model that never saw it."""
import pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold
d=pd.read_csv("Data/Clean/Analysis Table.csv"); d["segment"]=d.group+": "+d.group2
E=pd.read_csv("Analysis/Results/Expected Values.csv")
SRC={"label":"Source","value":"Global Findex 2025 (2024 survey) and World Bank indicators (nearest year within 2 years)"}
def save(n,rows,meta): json.dump({"rows":rows,"meta":[SRC]+meta},open(f"Dashboard/Data/{n}.json","w"),indent=1,default=float)
a=d[(d.year==2024)&(d.segment=="all: all")&d.pop_adult.notna()].copy()
a=a.merge(E[["iso3","country","unbanked_m","adults_m","priority","confident_below"]],on="iso3",suffixes=("_x",""))
# ---- 1. launch readiness
a=a.dropna(subset=["internet_users","electricity_access"]).copy()
a["readiness"]=((a.internet_users.rank(pct=True)+a.electricity_access.rank(pct=True))/2*100).round(1)
HI=75
a["group"]=np.where(a.account<HI,np.where(a.readiness>=50,"Launch now","Build the rails first"),np.where(a.readiness>=50,"Deepen use","Maintain"))
R=a[["country","iso3","income_group","account","readiness","internet_users","electricity_access","unbanked_m","priority","confident_below","group"]].round(1)
G=[]
for g,s in a.groupby("group"):
    top=s.sort_values("unbanked_m",ascending=False).head(4).country.str.replace(", Arab Rep.","").str.replace(", Islamic Rep.","").str.replace("Russian Federation","Russia").tolist()
    G.append({"group":g,"countries":len(s),"unbanked_m":round(s.unbanked_m.sum()),"examples":", ".join(top)})
save("readiness",R.to_dict("records"),[{"label":"Readiness score","value":"Average percentile rank (0 to 100) of internet use and electricity access across the economies. Country-level only."},{"label":"Groups","value":"Under 75% with an account is high exclusion. A readiness score of 50 or more is high readiness."}])
save("readiness_groups",G,[{"label":"Split","value":"Account ownership under 75% is high exclusion. Readiness of 50 or more is high readiness."}])
print(pd.DataFrame(G).to_string(index=False))
# ---- 2. entry points: the poorest 40% where the survey has all three measures, otherwise all adults
lab={"farm_payment":"Payments for farm produce","utility_payment":"Utility bill payments","business_borrowing":"Small-business credit"}
meas=["utility_payment","farm_payment","business_borrowing"]
def table(seg):
    p=d[(d.year==2024)&(d.segment==seg)][["iso3"]+meas].dropna(); return p.set_index("iso3"), p[meas].median()
poor,med_p=table("income: poorest 40%"); allr,med_a=table("all: all")
rows=[]
for iso in sorted(set(poor.index)|set(allr.index)):
    c=E[E.iso3==iso]
    if len(c)==0: continue
    if iso in poor.index: sh,med,basis=poor.loc[iso],med_p,"Poorest 40%"
    else: sh,med,basis=allr.loc[iso],med_a,"All adults"
    idx={k:sh[k]/med[k] for k in meas}; best=max(idx,key=idx.get)
    rows.append({"country":c.country.iloc[0],"iso3":iso,"farm":round(float(sh["farm_payment"]),1),"utility":round(float(sh["utility_payment"]),1),"business":round(float(sh["business_borrowing"]),1),"best":lab[best],"best_index":round(float(idx[best]),1),"basis":basis})
save("entry",rows,[{"label":"Measure","value":"Share of adults who were paid for farm produce, paid a utility bill, or borrowed to start or run a business. The best entry point is the payment whose share is highest compared with the median across economies (index 1.0 = typical). Uses the poorest 40% of adults where the survey has all three measures for them, otherwise all adults."}])
Ent=pd.DataFrame(rows); print(len(Ent),"countries;",int((Ent.basis=="Poorest 40%").sum()),"on the poorest 40%")
print(Ent[Ent.iso3.isin(["PAK","IDN","BGD","MEX","EGY","DZA","IRQ","COL","MDG","NER","PER","NGA","RUS"])].to_string(index=False))
# ---- 3. what-if (monotone in internet use and electricity access)
num=["year","gdp_per_capita_ppp","urban_pct","internet_users","literacy","co2_per_capita","pm25","farmland_pct","electricity_access","renewable_share"]; cat=["segment","income_group","region"]
d["gdp_per_capita_ppp"]=np.log(d.gdp_per_capita_ppp); d=d[d.account.notna()].reset_index(drop=True)
cst_idx=[num.index("internet_users"),num.index("electricity_access")]
def fit(X,y):
    pre=ColumnTransformer([("n","passthrough",num),("c",OneHotEncoder(handle_unknown="ignore",sparse_output=False),cat)]).fit(X)
    Xt=pre.transform(X); cst=[0]*Xt.shape[1]
    for i in cst_idx: cst[i]=1
    m=HistGradientBoostingRegressor(max_depth=4,learning_rate=0.06,max_iter=300,random_state=0,monotonic_cst=cst).fit(Xt,y)
    return lambda Z: m.predict(pre.transform(Z))
T=d[(d.year==2024)&(d.segment=="all: all")&d.iso3.isin(a.iso3)].copy()
T=T.dropna(subset=["internet_users","electricity_access"])
DI=[0,5,10,15,20,25,30]; DE=[0,5,10,20]; out=[]
for tr,te in GroupKFold(5).split(d,d.account,d.iso3):
    f=fit(d.iloc[tr][num+cat],d.iloc[tr].account); held=set(d.iloc[te].iso3)
    for r in T[T.iso3.isin(held)].itertuples():
        base=pd.DataFrame([r._asdict()])[num+cat] if False else T.loc[[r.Index],num+cat]
        pb=float(f(base)[0])
        for di in DI:
            for de in DE:
                z=base.copy(); z["internet_users"]=min(100,r.internet_users+di); z["electricity_access"]=min(100,r.electricity_access+de)
                out.append({"iso3":r.iso3,"di":di,"de":de,"change":round(float(f(z)[0])-pb,2)})
W=pd.DataFrame(out)
names=a.set_index("iso3").country.to_dict()
W["country"]=W.iso3.map(names)
chk=W[(W.de==0)&(W.di==10)].change; print("what-if: +10 internet points -> mean change",round(chk.mean(),2),"| share of countries with change>0:",round((chk>0).mean(),2),"| median",round(chk.median(),2))
chk=W[(W.de==10)&(W.di==0)].change; print("+10 electricity points -> mean",round(chk.mean(),2),"median",round(chk.median(),2))
base=T.set_index("iso3")[["internet_users","electricity_access"]].round(1)
rows=[]
for iso,g in W.groupby("iso3"):
    rows.append({"iso3":iso,"country":names[iso],"internet":float(base.loc[iso,"internet_users"]),"electricity":float(base.loc[iso,"electricity_access"]),"grid":[[int(x.di),int(x.de),float(x.change)] for x in g.itertuples()]})
save("whatif",rows,[{"label":"Method","value":"Gradient boosting with account ownership forced not to fall as internet use or electricity access rise. Each country is predicted by a model trained without it (5-fold, whole countries held out). The change is the scenario prediction minus the baseline prediction for the same country. Association, not cause."},{"label":"Grid","value":"Internet use +0 to +30 points and electricity access +0 to +20 points, capped at 100%."}])
print("what-if countries:",len(rows))
