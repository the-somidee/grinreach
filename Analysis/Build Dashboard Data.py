"""Builds the small tables behind the dashboard from Analysis/Results/Predictions.csv and Model Results.csv.
Run from the submission folder: python3 "Analysis/Build Dashboard Data.py"
Every table is written as {rows, meta} JSON in Dashboard/Data/."""
import pandas as pd, numpy as np, json
d=pd.read_csv("Analysis/Results/Predictions.csv")
res=pd.read_csv("Analysis/Results/Model Results.csv")
imp=pd.read_csv("Analysis/Results/Feature Importance.csv")
y=d[d.year==2024].copy()
a=y[(y.segment=="all: all")&y.pop_adult.notna()].copy()
a["unbanked_m"]=a.pop_adult*(1-a.account/100)/1e6
a["adults_m"]=a.pop_adult/1e6
wavg=lambda g,c:(g[c]*g.pop_adult).sum()/g.pop_adult.sum()
SRC={"label":"Source","value":"Global Findex 2025 (World Bank), survey year 2024, country-level data; World Bank indicators for model features"}
def save(name,rows,extra):
    json.dump({"rows":rows,"meta":[SRC]+extra},open(f"Dashboard/Data/{name}.json","w"),indent=1,default=float)
    print(name,len(rows))
# gaps
pairs=[("Education","secondary or more vs primary or less","education: secondary edu or more","education: prim edu or less"),
       ("Employment","in labour force vs out of it","laborforce: in laborforce","laborforce: out of laborforce"),
       ("Income","richest 60% vs poorest 40%","income: richest 60%","income: poorest 40%"),
       ("Age","25 and over vs 15 to 24","age_cat: age 25+","age_cat: ages 15-24"),
       ("Gender","men vs women","gender: men","gender: women"),
       ("Rural or urban","urban vs rural","urbanicity: urban","urbanicity: rural")]
low=["Low income","Lower middle income"]
G=[]
for name,txt,s1,s2 in pairs:
    x=y[y.segment==s1].set_index("iso3"); z=y[y.segment==s2].set_index("iso3")
    j=x[["account","income_group"]].join(z[["account"]],rsuffix="2",how="inner").dropna(); j["gap"]=j.account-j.account2
    G.append({"dimension":name,"comparison":txt,"gap_all":round(j.gap.median(),1),"gap_low":round(j[j.income_group.isin(low)].gap.median(),1),"economies":len(j)})
G=sorted(G,key=lambda r:-r["gap_all"])
save("gaps",G,[{"label":"Measure","value":"Median across economies of (account ownership of the first group minus the second), in percentage points. 'Low' means low and lower-middle income economies."}])
# income groups
order=["Low income","Lower middle income","Upper middle income","High income"]
r2024=y[y.segment=="all: all"]
I=[]
for g in order:
    s=a[a.income_group==g]; t=r2024[r2024.income_group==g]
    I.append({"income_group":g,"account_pct":round(wavg(s,"account"),1),"unbanked_m":round(s.unbanked_m.sum(),0),"economies":len(s),
              "farm_payment":round(t.farm_payment.median(),1),"business_borrowing":round(t.business_borrowing.median(),1),"utility_payment":round(t.utility_payment.median(),1)})
save("income_groups",I,[{"label":"Measure","value":"Account ownership is the adult-population-weighted share. Unbanked adults = adult population x (1 - account share). Activity shares are country medians."}])
# regions
R=[]
for g,s in a.groupby("region"):
    R.append({"region":g.replace(" (excluding high income)",""),"account_pct":round(wavg(s,"account"),1),"unbanked_m":round(s.unbanked_m.sum(),0)})
R=sorted(R,key=lambda r:-r["unbanked_m"])
save("regions",R,[{"label":"Measure","value":"Unbanked adults in millions = adult population x (1 - account share), economies with population data only."}])
# countries (expected values and ranges come from Model Upgrade.py)
E=pd.read_csv("Analysis/Results/Expected Values.csv")
C=E[["country","iso3","income_group","account","expected","low","high","diff","unbanked_m","adults_m","priority","confident_below"]].round(1).sort_values("unbanked_m",ascending=False)
save("countries",C.to_dict("records"),[{"label":"Expected","value":"What the model predicts for a country it has never seen, from income per person, internet use, region and other structural features (not other access measures)."},
     {"label":"Range","value":"A 90% prediction range from country-held-out errors, calibrated on all-adult rows."},
     {"label":"Priority","value":"Account ownership at least 10 points below expected and at least 10 million unbanked adults"},
     {"label":"Confirmed","value":"A priority country whose actual account ownership is below the low end of the range"}])
print(C[C.priority][["country","account","expected","unbanked_m","confident_below"]].to_string(index=False))
# kpis
K={"economies":len(a),"adults_bn":round(a.adults_m.sum()/1000,2),"account_pct":round(wavg(a,"account"),1),"unbanked_bn":round(a.unbanked_m.sum()/1000,2),
   "widest_gap_dimension":G[0]["dimension"],"widest_gap_pts":G[0]["gap_all"],"gender_gap_pts":[g for g in G if g["dimension"]=="Gender"][0]["gap_all"]}
m=res.set_index(["model","test"]).mean_abs_error_pts
K["model_error_pts"]=round(m[("Gradient boosting","Time split: train to 2021, test 2024")],1)
K["unseen_error_pts"]=round(m[("Gradient boosting","Unseen countries (5-fold)")],1)
K["unseen_r2"]=round(res.set_index(["model","test"]).r2[("Gradient boosting","Unseen countries (5-fold)")],2)
K["priority_countries"]=int(C.priority.sum()); K["priority_unbanked_m"]=round(C[C.priority].unbanked_m.sum(),0)
UP=json.load(open("Analysis/Results/Model Upgrade Summary.json"))
K["confident_countries"]=int((C.priority&C.confident_below).sum()); K["confident_unbanked_m"]=round(C[C.priority&C.confident_below].unbanked_m.sum(),0)
K["range_pts"]=round(UP["q90"],1); K["coverage_pct"]=round(UP["coverage_2024"]*100,0)
K["history_rows"]=UP["history"]["rows"]; K["history_model_error"]=UP["history"]["history_model_error"]; K["last_value_error"]=UP["history"]["last_value_error"]; K["structural_same_rows_error"]=UP["history"]["structural_ensemble_error_same_rows"]
save("kpis",[K],[{"label":"Scope","value":"141 economies with adult population figures in 2024"}])
# models (Model Comparison.csv from Model Upgrade.py, plus the group-average baseline from Model Results.csv)
MC=pd.read_csv("Analysis/Results/Model Comparison.csv").set_index("model")
M=[{"model":"Average for the group","error_pts":round(m[("Segment average (baseline)","Time split: train to 2021, test 2024")],1),"ci_low":None,"ci_high":None,"unseen_pts":None,"note":"Baseline"}]
for n,label,note in [("Linear model","Linear model",""),("Random forest","Random forest",""),("Extra trees","Extra trees",""),("Gradient boosting","Gradient boosting","Chosen"),("Gradient boosting (tuned)","Gradient boosting, tuned",""),("Ensemble","Ensemble of three","")]:
    r=MC.loc[n]; M.append({"model":label,"error_pts":float(r.error_2024),"ci_low":float(r.ci_low),"ci_high":float(r.ci_high),"unseen_pts":float(r.error_unseen),"note":note})
save("models",M,[{"label":"Test","value":"Trained on survey years to 2021, tested on 2024. Mean absolute error in percentage points, with a 90% bootstrap range over countries. Rural and urban rows excluded (2024 only). Tuning used only years before 2024."}])
# drivers
lab={"gdp_per_capita_ppp":"Income per person","co2_per_capita":"CO2 per person (stands in for development)","segment":"Group (gender, age, education...)","region":"World region","internet_users":"Internet use","pm25":"Air pollution (PM2.5)","farmland_pct":"Farmland share","income_group":"World Bank income group"}
D=[{"driver":lab[r.feature],"error_increase_pts":float(r.error_increase_pts)} for r in imp.itertuples() if r.feature in lab][:7]
save("drivers",D,[{"label":"Measure","value":"Increase in average error, in points, when the feature is scrambled (permutation importance, 2024 test set). Shows what the model relies on, not what causes inclusion."}])

# controls
CT=pd.read_csv("Analysis/Results/Environment Controls.csv")
save("controls",CT.to_dict("records"),[{"label":"Method","value":"Ordinary least squares with a 95% bootstrap range over countries. Country-level and correlational."}])
