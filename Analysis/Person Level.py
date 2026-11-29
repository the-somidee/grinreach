"""Person-level analysis of the Global Findex 2025 microdata (144,090 adults, 140 economies, 2024).
Run from the submission folder: python3 "Analysis/Person Level.py" <path to the microdata csv>
The microdata is NOT in this repository (World Bank terms bar redistribution). Only aggregated results are written.
A. Individual model: who has no account? Tested on countries the model never saw.
B. Who is left out: profiles with population-scaled counts.
C. What unbanked adults already do: farm sales, utility bills, business credit, phone use for farming information."""
import sys, pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score
from sklearn.inspection import permutation_importance
m=pd.read_csv(sys.argv[1],low_memory=False)
m=m[m.account.notna()].copy()
m["no_account"]=1-m.account
m["female01"]=(m.female==1).astype(float); m["workforce"]=(m.emp_in==1).astype(float); m.loc[m.emp_in.isna(),"workforce"]=np.nan
m["rural"]=(m.urbanicity==1).astype(float); m.loc[m.urbanicity.isna(),"rural"]=np.nan
SRC={"label":"Source","value":"Global Findex 2025 person-level survey (144,090 adults in 140 economies, 2024). Aggregated results only."}
def save(n,rows,meta): json.dump({"rows":rows,"meta":[SRC]+meta},open(f"Dashboard/Data/{n}.json","w"),indent=1,default=float)
# country context from the country-level table
ctx=pd.read_csv("Data/Clean/Analysis Table.csv"); ctx=ctx[(ctx.year==2024)&(ctx.group=="all")][["iso3","gdp_per_capita_ppp","internet_users","electricity_access"]]
ctx["gdp_per_capita_ppp"]=np.log(ctx.gdp_per_capita_ppp); ctx=ctx.rename(columns={"iso3":"economycode","gdp_per_capita_ppp":"c_gdp","internet_users":"c_internet","electricity_access":"c_elec"})
m=m.merge(ctx,on="economycode",how="left")
person=["female01","age","educ","inc_q","workforce","rural"]; ctxf=["c_gdp","c_internet","c_elec"]; cat=["regionwb"]
def pipe(kind,feats,usecat=True):
    pre=ColumnTransformer([("n",Pipeline([("i",SimpleImputer(strategy="median")),("s",StandardScaler())]) if kind=="lr" else "passthrough",feats)]+([("c",OneHotEncoder(handle_unknown="ignore",sparse_output=False),cat)] if usecat else []))
    clf=LogisticRegression(max_iter=500) if kind=="lr" else HistGradientBoostingClassifier(max_depth=4,learning_rate=0.06,max_iter=250,random_state=0)
    return Pipeline([("p",pre),("m",clf)])
y=m.no_account.values; w=m.wgt.values; g=m.economycode.values
variants=[("Logistic regression (person only)","lr",person,False),("Gradient boosting (person only)","hgb",person,False),("Gradient boosting (person and country context)","hgb",person+ctxf,True)]
rows=[]; oof={}
for name,kind,feats,uc in variants:
    p=np.zeros(len(m))
    for a,b in GroupKFold(5).split(m,y,g):
        mdl=pipe(kind,feats,uc).fit(m.iloc[a][feats+(cat if uc else [])],y[a]); p[b]=mdl.predict_proba(m.iloc[b][feats+(cat if uc else [])])[:,1]
    oof[name]=p; rows.append({"model":name,"auc":round(roc_auc_score(y,p,sample_weight=w),3)})
print(pd.DataFrame(rows).to_string(index=False))
best=max(rows,key=lambda r:r["auc"])["model"]; p=oof[best]
# lift: share of all unbanked (weighted) reached by contacting the top X% most at-risk adults
order=np.argsort(-p); cw=np.cumsum(w[order]); tot=cw[-1]; capt=np.cumsum((w*y)[order])/np.sum(w*y)
lift=[]
for q in [0.1,0.2,0.3,0.5]:
    i=np.searchsorted(cw,q*tot); lift.append({"contacted_pct":int(q*100),"reached_pct":round(float(capt[i])*100,1)})
print(pd.DataFrame(lift).to_string(index=False)); print("best model:",best)
save("person_models",rows,[{"label":"Test","value":"Predicting whether an adult has no account. Five-fold, whole economies held out, so every score is for economies the model never saw. AUC is weighted by the survey weights: 0.5 is chance, 1.0 is perfect."}])
save("person_lift",lift,[{"label":"Meaning","value":"If outreach contacted the adults the model ranks as most likely to have no account, this share of all adults without an account would be reached. Chance would reach the same share as contacted."}])
# importance on the best person-level model (permutation, drop in AUC)
feats=[f for n,k,f,u in variants if n==best][0]; uc=[u for n,k,f,u in variants if n==best][0]
a,b=next(GroupKFold(5).split(m,y,g)); mdl=pipe("hgb",feats,uc).fit(m.iloc[a][feats+(cat if uc else [])],y[a])
sub=m.iloc[b].sample(min(20000,len(b)),random_state=0); Xs=sub[feats+(cat if uc else [])]
pi=permutation_importance(mdl,Xs,sub.no_account,n_repeats=5,random_state=0,scoring="roc_auc")
lab={"female01":"Gender","age":"Age","educ":"Schooling","inc_q":"Household income","workforce":"In the workforce","rural":"Rural or urban","c_gdp":"Country income per person","c_internet":"Country internet use","c_elec":"Country electricity access","regionwb":"World region"}
imp=sorted([{"feature":lab[f],"auc_drop":round(float(v),3)} for f,v in zip(feats+(cat if uc else []),pi.importances_mean)],key=lambda r:-r["auc_drop"])
print(pd.DataFrame(imp).to_string(index=False)); save("person_importance",imp,[{"label":"Measure","value":"Drop in AUC when the feature is scrambled, on economies held out of training. Shows what the model relies on, not what causes exclusion."}])
# ---- B. profiles, scaled to population
m["poor40"]=np.where(m.inc_q.isna(),np.nan,(m.inc_q<=2).astype(float))
d=m.dropna(subset=["educ","poor40","rural"]).copy()
d["edu"]=d.educ.map({1:"primary schooling or less",2:"secondary schooling",3:"tertiary schooling"}); d["inc"]=np.where(d.poor40==1,"poorest 40%","richest 60%"); d["sex"]=np.where(d.female01==1,"women","men"); d["area"]=np.where(d.rural==1,"rural","urban")
econ=m.groupby("economycode").agg(popa=("pop_adult","first"),sw=("wgt","sum"))
d=d.merge(econ,left_on="economycode",right_index=True)
d["adults"]=d.popa*d.wgt/d.sw; d["unb"]=d.adults*d.no_account
tot_unb=d.unb.sum()/1e6; tot_ad=d.adults.sum()/1e6
P=d.groupby(["sex","edu","inc","area"]).agg(adults=("adults","sum"),unb=("unb","sum"),n=("no_account","size")).reset_index()
P["no_account_pct"]=(P.unb/P.adults*100).round(1); P["adults_m"]=(P.adults/1e6).round(0); P["unbanked_m"]=(P.unb/1e6).round(0); P["share_of_all_unbanked_pct"]=(P.unb/1e6/tot_unb*100).round(1)
P["profile"]=P.sex.str.capitalize()+" with "+P.edu+", "+P.inc+" income, "+P.area
P=P[P.n>=200].sort_values("unbanked_m",ascending=False)
print("total adults m",round(tot_ad),"unbanked m",round(tot_unb)); print(P.head(8)[["profile","no_account_pct","unbanked_m","share_of_all_unbanked_pct","n"]].to_string(index=False))
save("person_profiles",P.head(10)[["profile","no_account_pct","adults_m","unbanked_m","share_of_all_unbanked_pct","n"]].to_dict("records"),[{"label":"Measure","value":"Profiles combine gender, schooling, household income (poorest 40% or richest 60% within the economy) and rural or urban. Counts scale each economy's weighted shares to its adult population. Profiles with fewer than 200 respondents are left out."}])
# ---- C. what unbanked adults already do
u=m[m.no_account==1].copy(); u=u.merge(econ,left_on="economycode",right_index=True); u["pw"]=u.popa*u.wgt/u.sw
def share(df,cond,col):
    x=df[df[col].notna()]; 
    return (np.nan,0) if len(x)==0 else (float(np.average(cond(x),weights=x.pw)),len(x))
rows=[]
names=pd.read_csv("Analysis/Results/Expected Values.csv").set_index("iso3").country.to_dict()
focus=["PAK","EGY","DZA","MDG","NER","IDN","BGD","MEX","NGA"]
def row(label,df,popa,unb_share):
    ag,nag=share(df,lambda x:x.receive_agriculture.isin([1,2,3]),"receive_agriculture"); agc,_=share(df,lambda x:x.receive_agriculture==2,"receive_agriculture")
    ut,nut=share(df,lambda x:x.pay_utilities.isin([1,2,3]),"pay_utilities"); utc,_=share(df,lambda x:x.pay_utilities==2,"pay_utilities")
    bz,nbz=share(df,lambda x:x.fin22e==1,"fin22e")
    f=df[df.fin44.notna()&df.receive_agriculture.isin([1,2,3])]; fm=float(np.average(f.fin44==1,weights=f.pw)) if len(f)>=40 else np.nan
    unb_m=popa*unb_share/1e6
    return {"country":label,"unbanked_m":round(unb_m,1),"farm_sellers_pct":round(ag*100,1) if ag==ag else None,"farm_cash_only_m":round(unb_m*agc,1) if agc==agc else None,"utility_cash_only_m":round(unb_m*utc,1) if utc==utc else None,"business_credit_pct":round(bz*100,1) if bz==bz else None,"farm_phone_info_pct":round(fm*100,1) if fm==fm else None,"n_unbanked":int(len(df)),"n_farm_sellers":int(len(f))}
for iso in focus:
    e=m[m.economycode==iso]
    if len(e)==0: continue
    us=u[u.economycode==iso]; ush=float(np.average(e.no_account,weights=e.wgt)); popa=float(e.pop_adult.iloc[0])
    rows.append({**row(names.get(iso,iso),us,popa,ush),"iso3":iso})
alls=u
tot=row("All 140 economies (population-weighted)",alls,tot_unb*1e6,1.0)
print(pd.DataFrame(rows+[tot]).drop(columns=["iso3"]).to_string(index=False))
save("person_resource",rows+[{**tot,"iso3":"ALL"}],[{"label":"Measure","value":"Among adults with NO account. Farm sellers: sold agricultural products in the past year. Cash only: paid or was paid only in cash. Business credit: borrowed to start or operate a business. Phone information: uses a phone or the internet for weather, pest or farming information (asked of farm sellers only; shown when at least 40 respondents). Millions scale the share to the adult population."}])
# ---- D. farm sellers: do those with an account use phone or internet for farming information more? (association)
f=m[m.receive_agriculture.isin([1,2,3])&m.fin44.isin([1,2])&m.educ.notna()&m.inc_q.notna()&m.rural.notna()&m.workforce.notna()].copy()
f["uses_info"]=(f.fin44==1).astype(int); f["acct"]=f.account.astype(int)
raw_yes=float(np.average(f[f.acct==1].uses_info,weights=f[f.acct==1].wgt)); raw_no=float(np.average(f[f.acct==0].uses_info,weights=f[f.acct==0].wgt))
ctrl=["acct","female01","age","educ","inc_q","workforce","rural"]
def odds(df):
    X=pd.concat([df[ctrl].reset_index(drop=True),pd.get_dummies(df.economycode,drop_first=True).reset_index(drop=True).astype(float)],axis=1)
    X[["age","educ","inc_q"]]=(X[["age","educ","inc_q"]]-X[["age","educ","inc_q"]].mean())/X[["age","educ","inc_q"]].std()
    mdl=LogisticRegression(max_iter=2000,C=1.0).fit(X,df.uses_info.values,sample_weight=df.wgt.values); return float(np.exp(mdl.coef_[0][0]))
point=odds(f); rng=np.random.default_rng(3); bs=[]
for _ in range(100):
    i=rng.integers(0,len(f),len(f)); bs.append(odds(f.iloc[i].reset_index(drop=True)))
lo,hi=np.percentile(bs,[2.5,97.5])
L=[{"measure":"Farm sellers who use a phone or the internet for weather, pest or farming information","with_account_pct":round(raw_yes*100,1),"without_account_pct":round(raw_no*100,1),"odds_ratio":round(point,2),"low":round(float(lo),2),"high":round(float(hi),2),"farm_sellers":int(len(f)),"economies":int(f.economycode.nunique())}]
print(L)
save("person_link",L,[{"label":"Method","value":"Adults who sold agricultural products in the past year and were asked about phone or internet use for farming information. Odds ratio from a logistic regression of that use on having an account, controlling for gender, age, schooling, household income, workforce status, rural or urban and country. 95% range from 100 bootstrap resamples. An association, not a cause: people who use phones for information may also find accounts easier."}])
K={"respondents":int(len(m)),"economies":int(m.economycode.nunique()),"best_auc":max(r["auc"] for r in rows if False) if False else None}
save("person_summary",[{"respondents":int(len(m)),"economies":int(m.economycode.nunique()),"unbanked_total_m":round(float(tot_unb),0)}],[])
json.dump({"respondents":int(len(m)),"economies":int(m.economycode.nunique()),"unbanked_total_m":round(float(tot_unb),0),"best_model":best},open("Analysis/Results/Person Level Summary.json","w"),indent=1)
