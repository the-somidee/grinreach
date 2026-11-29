"""Model upgrade for the Finance track. Run from the submission folder: python3 "Analysis/Model Upgrade.py"
1. Compare several model types and tune the best one. Tuning only ever sees survey years before 2024, so the 2024 test is untouched.
2. Add a history-aware model for countries with an earlier survey.
3. Add prediction ranges (split conformal) and check how often 2024 actuals fall inside them.
Targets account ownership (% of adults). All features are structural, never other access measures."""
import pandas as pd, numpy as np, json, warnings
warnings.filterwarnings("ignore")
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, ExtraTreesRegressor
from sklearn.model_selection import GroupKFold, RandomizedSearchCV
from sklearn.metrics import mean_absolute_error, r2_score
rng=np.random.default_rng(0)
d=pd.read_csv("Data/Clean/Analysis Table.csv"); d["segment"]=d.group+": "+d.group2
d["gdp_per_capita_ppp"]=np.log(d.gdp_per_capita_ppp)
d=d[d.account.notna()].reset_index(drop=True)
num=["year","gdp_per_capita_ppp","urban_pct","internet_users","literacy","co2_per_capita","pm25","farmland_pct","electricity_access","renewable_share"]
cat=["segment","income_group","region"]
# history: the account share of the same country and group at the most recent earlier survey
d=d.sort_values(["iso3","segment","year"]); d["prev_account"]=d.groupby(["iso3","segment"]).account.shift(1); d["prev_year"]=d.groupby(["iso3","segment"]).year.shift(1); d["prev_gap"]=d.year-d.prev_year
d=d.sort_index().sort_values(["iso3","segment","year"]).reset_index(drop=True)
tr=d.year<2024; te=(d.year==2024)&(d.group!="urbanicity")
def pre(model_num,dense=True,impute=True):
    steps=[("i",SimpleImputer(strategy="median"))] if impute else []
    return ColumnTransformer([("n",Pipeline(steps+[("s",StandardScaler())]) if impute else "passthrough",model_num),("c",OneHotEncoder(handle_unknown="ignore",sparse_output=False),cat)])
def make(name,params=None,feats=num):
    if name=="Linear model": return Pipeline([("p",pre(feats)),("m",RidgeCV(alphas=np.logspace(-2,3,20)))])
    if name=="Random forest": return Pipeline([("p",pre(feats)),("m",RandomForestRegressor(n_estimators=400,min_samples_leaf=3,n_jobs=-1,random_state=0))])
    if name=="Extra trees": return Pipeline([("p",pre(feats)),("m",ExtraTreesRegressor(n_estimators=400,min_samples_leaf=3,n_jobs=-1,random_state=0))])
    p=dict(max_depth=4,learning_rate=0.06,max_iter=300,random_state=0); p.update(params or {})
    return Pipeline([("p",pre(feats,impute=False)),("m",HistGradientBoostingRegressor(**p))])
# ---- tune boosting on years before 2024 only, folds by country
Xtr=d[tr][num+cat]; ytr=d[tr].account; gtr=d[tr].iso3
grid=dict(m__learning_rate=[0.03,0.05,0.08,0.12],m__max_depth=[3,4,6,None],m__max_leaf_nodes=[15,31,63],m__min_samples_leaf=[10,20,40],m__l2_regularization=[0,0.1,1,5],m__max_iter=[200,400,600])
rs=RandomizedSearchCV(make("Gradient boosting"),grid,n_iter=24,cv=list(GroupKFold(5).split(Xtr,ytr,gtr)),scoring="neg_mean_absolute_error",random_state=0,n_jobs=-1).fit(Xtr,ytr)
best={k.replace("m__",""):v for k,v in rs.best_params_.items()}; print("tuned:",best,"cv MAE",round(-rs.best_score_,2))
names=["Linear model","Random forest","Extra trees","Gradient boosting","Gradient boosting (tuned)","Ensemble"]
def build(n): return make("Gradient boosting",best) if n=="Gradient boosting (tuned)" else make(n)
def fit_pred(n,Xa,ya,Xb):
    if n=="Ensemble": return np.mean([fit_pred(k,Xa,ya,Xb) for k in ["Random forest","Extra trees","Gradient boosting (tuned)"]],axis=0)
    return build(n).fit(Xa,ya).predict(Xb)
res=[]; preds_te={}; oof_all={}
for n in names:
    p=fit_pred(n,d[tr][num+cat],d[tr].account,d[te][num+cat]); preds_te[n]=p; e=np.abs(d[te].account.values-p)
    iso=d[te].iso3.values; cs=np.unique(iso); bs=[np.mean(np.concatenate([e[iso==c] for c in rng.choice(cs,len(cs))])) for _ in range(300)]
    oof=np.zeros(len(d))
    for a,b in GroupKFold(5).split(d,d.account,d.iso3): oof[b]=fit_pred(n,d.iloc[a][num+cat],d.iloc[a].account,d.iloc[b][num+cat])
    oof_all[n]=oof
    res.append({"model":n,"error_2024":round(e.mean(),2),"ci_low":round(np.percentile(bs,5),2),"ci_high":round(np.percentile(bs,95),2),"r2_2024":round(r2_score(d[te].account,p),3),"error_unseen":round(mean_absolute_error(d.account,oof),2),"r2_unseen":round(r2_score(d.account,oof),3)})
R=pd.DataFrame(res); print(R.to_string(index=False))
# ---- history-aware model (needs an earlier survey of the same country and group)
h=d[te&d.prev_account.notna()]; hist_feats=num+["prev_account","prev_gap"]
def hist_model(): return Pipeline([("p",pre(hist_feats,impute=False)),("m",HistGradientBoostingRegressor(**{**dict(max_depth=4,learning_rate=0.06,max_iter=300,random_state=0),**best}))])
Xh=d[tr][hist_feats+cat]; hm=hist_model().fit(Xh,d[tr].account); ph=hm.predict(h[hist_feats+cat])
persist=mean_absolute_error(h.account,h.prev_account)
struct_same=mean_absolute_error(h.account,pd.Series(preds_te["Ensemble"],index=d[te].index).loc[h.index])
H={"rows":int(len(h)),"history_model_error":round(mean_absolute_error(h.account,ph),2),"last_value_error":round(persist,2),"structural_ensemble_error_same_rows":round(struct_same,2)}
print("history-aware:",H)
# ---- prediction ranges: split conformal from country-held-out residuals of the chosen structural model
chosen=R.sort_values("error_unseen").iloc[0].model; print("chosen by unseen-country error:",chosen)
# calibrated on the all-adults rows only, because that is what the country screen scores
allmask=(d.segment=="all: all").values
res_tr=np.abs(d.account.values-oof_all[chosen])[(tr.values&allmask)]; q90=float(np.quantile(res_tr,0.90))
te_all=te.values&allmask
inside=float(np.mean(np.abs(d.account.values-np.asarray(pd.Series(preds_te[chosen],index=d[te].index).reindex(d.index)))[te_all]<=q90))
print("q90 half-width",round(q90,1),"coverage on 2024",round(inside,3),"mean width",round(2*q90,1))
# ---- final expected values for 2024 all-adult rows: country held out
a24=d[(d.year==2024)&(d.segment=="all: all")&d.pop_adult.notna()].copy()
a24["expected"]=np.clip(oof_all[chosen][a24.index],0,100)
a24["half_width"]=q90; a24["low"]=np.clip(a24.expected-q90,0,100); a24["high"]=np.clip(a24.expected+q90,0,100)
a24["diff"]=a24.account-a24.expected
a24["confident_below"]=a24.account<a24.low
a24["unbanked_m"]=a24.pop_adult*(1-a24.account/100)/1e6; a24["adults_m"]=a24.pop_adult/1e6
a24["priority"]=(a24["diff"]<=-10)&(a24.unbanked_m>=10)
a24[["country","iso3","income_group","region","account","expected","low","high","diff","unbanked_m","adults_m","priority","confident_below"]].round(2).to_csv("Analysis/Results/Expected Values.csv",index=False)
pri=a24[a24.priority].sort_values("unbanked_m",ascending=False)
print("priority:",len(pri),round(pri.unbanked_m.sum()),"| confident below range:",int(a24.confident_below.sum()),"| both:",int((a24.priority&a24.confident_below).sum()))
print(pri[["country","account","expected","low","unbanked_m","confident_below"]].round(1).to_string(index=False))
R.to_csv("Analysis/Results/Model Comparison.csv",index=False)
json.dump({"tuned_params":best,"history":H,"chosen":chosen,"q90":q90,"coverage_2024":inside},open("Analysis/Results/Model Upgrade Summary.json","w"),indent=1,default=float)
