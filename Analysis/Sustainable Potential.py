"""Person-level evidence on sustainable potential and climate exposure, from the Findex 2025 microdata.
Run from the submission folder: python3 "Analysis/Sustainable Potential.py" <path to the microdata csv>
The microdata is not in the repository. Only aggregate results are written.
1. Farm sellers by account and by use of phone or internet for farming information (a proxy for resource-smart practice).
2. Climate exposure: severe weather in the past three years, what it cost, and who has no account.
3. Resilience: among adults hit by severe weather, does having an account go with being able to find emergency money?
4. A model of who shows the resource-smart proxy, tested on economies it never saw."""
import sys, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.inspection import permutation_importance
m=pd.read_csv(sys.argv[1],low_memory=False); m=m[m.account.notna()].copy()
econ=m.groupby("economycode").agg(popa=("pop_adult","first"),sw=("wgt","sum"))
m=m.merge(econ,left_on="economycode",right_index=True); m["pw"]=m.popa*m.wgt/m.sw
m["female01"]=(m.female==1).astype(float); m["workforce"]=np.where(m.emp_in.isna(),np.nan,(m.emp_in==1).astype(float)); m["rural"]=np.where(m.urbanicity.isna(),np.nan,(m.urbanicity==1).astype(float))
SRC={"label":"Source","value":"Global Findex 2025 person-level survey (2024). Aggregated results only."}
def save(n,rows,meta): json.dump({"rows":rows,"meta":[SRC]+meta},open(f"Dashboard/Data/{n}.json","w"),indent=1,default=float)
rng=np.random.default_rng(5)
REG=lambda s:s.replace(" (excluding high income)","")
# ---- 1. farm sellers: account x uses phone or internet for farming information
asked=m.groupby("economycode").receive_agriculture.apply(lambda s:s.notna().any()); ag_econ=set(asked[asked].index)
a=m[m.economycode.isin(ag_econ)&m.receive_agriculture.notna()].copy(); a["farm"]=a.receive_agriculture.isin([1,2,3])
tot_adults=a.pw.sum()/1e6
f=a[a.farm&a.fin44.isin([1,2])].copy(); f["uses_info"]=(f.fin44==1)
groups=[("Has an account, uses a phone or the internet for farming information",1,True),("Has an account, does not",1,False),("No account, uses a phone or the internet for farming information",0,True),("No account, does not",0,False)]
Q=[]; farm_total=f.pw.sum()/1e6
for lab,acc,info in groups:
    s=f[(f.account==acc)&(f.uses_info==info)]; Q.append({"group":lab,"adults_m":round(s.pw.sum()/1e6,1),"share_of_farm_sellers_pct":round(s.pw.sum()/1e6/farm_total*100,1),"respondents":int(len(s))})
print("economies asked:",len(ag_econ),"| adults in them (m):",round(tot_adults),"| farm sellers (m):",round(farm_total,1)); print(pd.DataFrame(Q).to_string(index=False))
save("sp_quadrants",Q,[{"label":"Scope","value":f"Adults who sold agricultural products in the past year, in the {len(ag_econ)} economies asked the farm questions ({round(farm_total)} million farm sellers, scaled to adult population). Phone or internet use for weather, pest or farming information is a proxy for resource-smart practice."}])
R=[]
for r,s in f[(f.account==0)&f.uses_info].groupby("regionwb"):
    R.append({"region":REG(r),"adults_m":round(s.pw.sum()/1e6,1),"respondents":int(len(s))})
R=sorted(R,key=lambda x:-x["adults_m"]); print(pd.DataFrame(R).to_string(index=False))
save("sp_regions",R,[{"label":"Measure","value":"Adults with no account who sold farm produce and use a phone or the internet for farming information, by region, in the economies asked."}])
# ---- 2. climate exposure
cx=m[m.fin24c.isin([1,2])].copy(); cx["hit"]=(cx.fin24c==1); cex=set(cx.economycode)
tot_cx=cx.pw.sum()/1e6; hit=cx[cx.hit]
rowsC=[{"measure":"Economies asked about severe weather","value":len(cex),"unit":"economies"},
       {"measure":"Adults who experienced a natural disaster or severe weather event in the past three years","value":round(hit.pw.sum()/1e6),"unit":"million adults"},
       {"measure":"Share of adults who experienced one","value":round(hit.pw.sum()/cx.pw.sum()*100,1),"unit":"%"},
       {"measure":"Of those, adults with no account","value":round(hit[hit.account==0].pw.sum()/1e6),"unit":"million adults"},
       {"measure":"Share of those hit who have no account","value":round(hit[hit.account==0].pw.sum()/hit.pw.sum()*100,1),"unit":"%"}]
for col,lab in [("fin24d1","Lost income or could not work (self or household)"),("fin24d2","Damage to home or livestock")]:
    s=hit[hit[col].isin([1,2])]; rowsC.append({"measure":lab+", of those hit","value":round(float(np.average(s[col]==1,weights=s.pw))*100,1),"unit":"%"})
s=hit[(hit.account==1)&hit.fin24d3.isin([1,2])]; rowsC.append({"measure":"Account holders hit who could not use their account to withdraw or send or receive money","value":round(float(np.average(s.fin24d3==1,weights=s.pw))*100,1),"unit":"%"})
for r in rowsC: print(r)
save("sp_climate",rowsC,[{"label":"Scope","value":f"{len(cex)} economies asked about natural disasters or severe weather in the past three years. Millions scale weighted shares to adult population."}])
RC=[]
for r,s in hit.groupby("regionwb"):
    RC.append({"region":REG(r),"hit_m":round(s.pw.sum()/1e6),"hit_no_account_m":round(s[s.account==0].pw.sum()/1e6),"hit_pct":round(s.pw.sum()/cx[cx.regionwb==r].pw.sum()*100,1),"no_account_pct":round(s[s.account==0].pw.sum()/s.pw.sum()*100,1),"respondents":int(len(s))})
RC=sorted(RC,key=lambda x:-x["hit_no_account_m"]); print(pd.DataFrame(RC).to_string(index=False))
save("sp_climate_regions",RC,[{"label":"Measure","value":"Adults who experienced severe weather in the past three years, and how many of them have no account, by region, in the economies asked."}])
# ---- 3. resilience: could not come up with emergency money (fin24 == 7) vs having an account
h=hit[hit.fin24.isin([1,2,3,4,5,6,7])&hit.educ.notna()&hit.inc_q.notna()&hit.rural.notna()&hit.workforce.notna()].copy(); h["no_money"]=(h.fin24==7).astype(int)
raw_yes=float(np.average(h[h.account==1].no_money,weights=h[h.account==1].wgt)); raw_no=float(np.average(h[h.account==0].no_money,weights=h[h.account==0].wgt))
ctrl=["account","female01","age","educ","inc_q","workforce","rural"]
def odds(df):
    X=pd.concat([df[ctrl].reset_index(drop=True),pd.get_dummies(df.economycode,drop_first=True).reset_index(drop=True).astype(float)],axis=1)
    for c in ["age","educ","inc_q"]: X[c]=(X[c]-X[c].mean())/X[c].std()
    return float(np.exp(LogisticRegression(max_iter=2000).fit(X,df.no_money.values,sample_weight=df.wgt.values).coef_[0][0]))
pt=odds(h); bs=[odds(h.iloc[rng.integers(0,len(h),len(h))].reset_index(drop=True)) for _ in range(100)]; lo,hi=np.percentile(bs,[2.5,97.5])
RES=[{"measure":"Adults hit by severe weather who could not come up with emergency money within 30 days","with_account_pct":round(raw_yes*100,1),"without_account_pct":round(raw_no*100,1),"odds_ratio":round(pt,2),"low":round(float(lo),2),"high":round(float(hi),2),"adults":int(len(h)),"economies":int(h.economycode.nunique())}]
print(RES); save("sp_resilience",RES,[{"label":"Method","value":"Weighted logistic regression of 'could not come up with emergency money in 30 days' on having an account, among adults who experienced severe weather in the past three years, controlling for gender, age, schooling, household income, workforce status, rural or urban and country. An odds ratio below 1 means an account goes with a lower chance. 95% range from 100 bootstrap resamples. An association, not a cause."}])
# ---- 4. who shows the resource-smart proxy? tested on economies the model never saw
ctx=pd.read_csv("Data/Clean/Analysis Table.csv"); ctx=ctx[(ctx.year==2024)&(ctx.group=="all")][["iso3","gdp_per_capita_ppp","internet_users","electricity_access"]]
ctx["c_gdp"]=np.log(ctx.gdp_per_capita_ppp); ctx=ctx.rename(columns={"iso3":"economycode","internet_users":"c_internet","electricity_access":"c_elec"})[["economycode","c_gdp","c_internet","c_elec"]]
g=f.merge(ctx,on="economycode",how="left"); feats=["account","female01","age","educ","inc_q","workforce","rural","c_gdp","c_internet","c_elec"]
y=g["uses_info"].astype(int).values; w=g.wgt.values; oof=np.zeros(len(g)); X=g[feats]
for tr,te in GroupKFold(5).split(X,y,g.economycode):
    oof[te]=HistGradientBoostingClassifier(max_depth=3,learning_rate=0.05,max_iter=200,random_state=0).fit(X.iloc[tr],y[tr]).predict_proba(X.iloc[te])[:,1]
auc=roc_auc_score(y,oof,sample_weight=w)
tr,te=next(GroupKFold(5).split(X,y,g.economycode)); mdl=HistGradientBoostingClassifier(max_depth=3,learning_rate=0.05,max_iter=200,random_state=0).fit(X.iloc[tr],y[tr])
pi=permutation_importance(mdl,X.iloc[te],y[te],n_repeats=10,random_state=0,scoring="roc_auc")
lab={"account":"Has an account","female01":"Gender","age":"Age","educ":"Schooling","inc_q":"Household income","workforce":"In the workforce","rural":"Rural or urban","c_gdp":"Country income per person","c_internet":"Country internet use","c_elec":"Country electricity access"}
imp=sorted([{"feature":lab[c],"auc_drop":round(float(v),3)} for c,v in zip(feats,pi.importances_mean)],key=lambda r:-r["auc_drop"])
print("AUC resource-smart proxy model (unseen economies):",round(auc,3),"| farm sellers:",len(g)); print(pd.DataFrame(imp).to_string(index=False))
# who is most likely to show the practice among those with no account: top profile-level view
g["p"]=oof; ub=g[g.account==0]
g["edu"]=g.educ.map({1:"primary schooling or less",2:"secondary schooling",3:"tertiary schooling"})
P=g.groupby(["edu"]).apply(lambda s:pd.Series({"uses_info_pct":round(float(np.average(s["uses_info"],weights=s.pw))*100,1),"n":len(s)})).reset_index(); print(P.to_string(index=False))
save("sp_model",[{"model":"Gradient boosting: who uses a phone or the internet for farming information","auc":round(float(auc),3),"farm_sellers":int(len(g)),"economies":int(g.economycode.nunique())}],[{"label":"Test","value":"Five-fold, whole economies held out. AUC is weighted by the survey weights (0.5 is chance, 1.0 is perfect). The proxy is use of a phone or the internet for weather, pest or farming information among adults who sold farm produce."}])
save("sp_importance",imp,[{"label":"Measure","value":"Drop in AUC when the feature is scrambled, on economies held out of training. Shows what the model relies on, not what causes the practice."}])
