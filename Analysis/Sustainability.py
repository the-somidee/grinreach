"""Sustainability analysis for the Finance track. Run from the submission folder: python3 "Analysis/Sustainability.py"
A. Do environmental indicators help predict financial inclusion? Three targets, with and without them.
B. Correlation of inclusion with environmental pressure, overall and within income groups.
C. Country screen: exclusion against environmental pressure, four groups.
All environmental indicators are COUNTRY-LEVEL. Nothing here measures whether a person or business is sustainable."""
import pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.metrics import mean_absolute_error
from scipy.stats import spearmanr
d=pd.read_csv("Data/Clean/Analysis Table.csv"); d["segment"]=d.group+": "+d.group2
d["gdp_per_capita_ppp"]=np.log(d.gdp_per_capita_ppp)
base=["year","gdp_per_capita_ppp","urban_pct","internet_users","literacy"]; env=["co2_per_capita","pm25","farmland_pct","electricity_access","renewable_share"]
cat=["segment","income_group","region"]
def pipe(num):
    pre=ColumnTransformer([("n","passthrough",num),("c",OneHotEncoder(handle_unknown="ignore",sparse_output=False),cat)])
    return Pipeline([("p",pre),("m",HistGradientBoostingRegressor(max_depth=4,learning_rate=0.06,max_iter=300,random_state=0))])
# ---- A. ablation
targets={"account":"Has an account","digital_payment":"Made or received a digital payment","formal_borrowing":"Borrowed from a formal institution or mobile money"}
rows=[]
for t,label in targets.items():
    x=d[d[t].notna()]
    for name,num in [("Without environmental indicators",base),("With environmental indicators",base+env)]:
        tr=x.year<2024; te=(x.year==2024)&(x.group!="urbanicity")
        p=pipe(num).fit(x[tr][num+cat],x[tr][t]); mt=mean_absolute_error(x[te][t],p.predict(x[te][num+cat]))
        oof=np.zeros(len(x))
        for a,b in GroupKFold(5).split(x,x[t],x.iso3): oof[b]=pipe(num).fit(x.iloc[a][num+cat],x.iloc[a][t]).predict(x.iloc[b][num+cat])
        mu=mean_absolute_error(x[t],oof)
        rows.append({"target":label,"features":name,"error_2024_pts":round(mt,2),"error_unseen_countries_pts":round(mu,2),"rows":int(len(x))})
A=pd.DataFrame(rows); A.to_csv("Analysis/Results/Environment Ablation.csv",index=False); print(A.to_string(index=False))
# ---- C. country screen (2024, all adults)
a=d[(d.year==2024)&(d.segment=="all: all")&d.pop_adult.notna()].copy()
a["carbon_intensity"]=a.co2_per_capita/(np.exp(a.gdp_per_capita_ppp)/1000)   # tonnes CO2 per $1,000 of GDP (PPP)
a=a.dropna(subset=["carbon_intensity","pm25","account"]).copy()
a["pressure"]=((a.carbon_intensity.rank(pct=True)+a.pm25.rank(pct=True))/2*100).round(1)
a["unbanked_m"]=a.pop_adult*(1-a.account/100)/1e6
# ---- B. correlations
B=[]
for g,s in [("All economies",a)]+[(k,v) for k,v in a.groupby("income_group")]:
    if len(s)>=12:
        r=spearmanr(s.pressure,s.account); B.append({"group":g,"economies":len(s),"spearman":round(r.statistic,2),"p_value":round(r.pvalue,3)})
B=pd.DataFrame(B); B.to_csv("Analysis/Results/Environment Correlation.csv",index=False); print(B.to_string(index=False))
HI=75  # account share below this = "high exclusion"
a["quadrant"]=np.where(a.account<HI,np.where(a.pressure>=50,"Reach with efficiency","Reach early, keep it light"),np.where(a.pressure>=50,"Greening opportunity","Model market"))
Q=[]
for q,s in a.groupby("quadrant"):
    top=s.sort_values("unbanked_m",ascending=False).head(4).country.str.replace(", Arab Rep.","").str.replace(", Islamic Rep.","").tolist()
    Q.append({"quadrant":q,"countries":len(s),"unbanked_m":round(s.unbanked_m.sum()),"examples":", ".join(top)})
Q=pd.DataFrame(Q); print(Q.to_string(index=False))
C=a[["country","iso3","income_group","account","pressure","carbon_intensity","pm25","unbanked_m","quadrant"]].round(1)
SRC={"label":"Source","value":"Global Findex 2025 (2024 survey) and World Bank indicators (nearest year within 2 years)"}
def save(n,rows,meta): json.dump({"rows":rows,"meta":[SRC]+meta},open(f"Dashboard/Data/{n}.json","w"),indent=1,default=float)
save("pressure",C.to_dict("records"),[{"label":"Pressure score","value":"Average percentile rank (0 to 100) of carbon intensity (tonnes CO2 per $1,000 GDP PPP) and PM2.5 air pollution across the economies. Country-level only."},{"label":"High exclusion","value":"Fewer than 75% of adults have an account"}])
save("quadrants",Q.to_dict("records"),[{"label":"Split","value":"Account ownership under 75% is high exclusion. Pressure score of 50 or more is high pressure."}])
save("ablation",A.to_dict("records"),[{"label":"Test","value":"Gradient boosting. Time split: train to 2021, test 2024 (rural and urban rows excluded). Unseen countries: 5-fold with whole countries held out."}])
save("correlation",B.to_dict("records"),[{"label":"Measure","value":"Spearman rank correlation between the pressure score and account ownership, 2024, economies with both measures."}])
print("priority countries and their groups:"); print(C[C.country.isin(["Pakistan","Indonesia","Bangladesh","Mexico","Egypt, Arab Rep.","Nigeria","India","China"])][["country","account","pressure","carbon_intensity","pm25","quadrant"]].to_string(index=False))
