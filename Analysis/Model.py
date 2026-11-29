"""Predicts account ownership (% of adults) from structural features only (no other access measures, to avoid leakage).
Two tests: (1) train on 2011-2021, test on 2024; (2) hold out whole countries (5-fold).
Run from the submission folder: python3 "Analysis/Model.py" """
import pandas as pd, numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, r2_score
d=pd.read_csv("Data/Clean/Analysis Table.csv")
d=d[d.account.notna()].copy()
d["segment"]=d.group+": "+d.group2
num=["year","co2_per_capita","pm25","farmland_pct","electricity_access","renewable_share","gdp_per_capita_ppp","urban_pct","internet_users","literacy"]
cat=["segment","income_group","region"]
d["gdp_per_capita_ppp"]=np.log(d.gdp_per_capita_ppp)
X=d[num+cat]; y=d.account
def pipe(kind):
    if kind=="ridge":
        pre=ColumnTransformer([("n",Pipeline([("i",SimpleImputer(strategy="median")),("s",StandardScaler())]),num),
                               ("c",OneHotEncoder(handle_unknown="ignore"),cat)])
        return Pipeline([("p",pre),("m",RidgeCV(alphas=np.logspace(-2,3,20)))])
    pre=ColumnTransformer([("n","passthrough",num),("c",OneHotEncoder(handle_unknown="ignore",sparse_output=False),cat)])
    return Pipeline([("p",pre),("m",HistGradientBoostingRegressor(max_depth=4,learning_rate=0.06,max_iter=300,random_state=0))])
res=[]
# baseline: average by segment from the training years
tr=d.year<2024; te=(d.year==2024)&(d.group!="urbanicity")  # rural/urban exists only in 2024, so it cannot be tested on a future year
base=d[tr].groupby("segment").account.mean(); pb=d[te].segment.map(base)
res.append(("Segment average (baseline)","Time split: train to 2021, test 2024",mean_absolute_error(y[te],pb),r2_score(y[te],pb)))
preds={}
for k,name in [("ridge","Linear model (ridge)"),("hgb","Gradient boosting")]:
    p=pipe(k).fit(X[tr],y[tr]); pr=p.predict(X[te]); preds[k]=pr
    res.append((name,"Time split: train to 2021, test 2024",mean_absolute_error(y[te],pr),r2_score(y[te],pr)))
    oof=np.zeros(len(d))
    for a,b in GroupKFold(5).split(X,y,d.iso3):
        oof[b]=pipe(k).fit(X.iloc[a],y.iloc[a]).predict(X.iloc[b])
    res.append((name,"Unseen countries (5-fold)",mean_absolute_error(y,oof),r2_score(y,oof)))
    if k=="hgb": d["pred_unseen"]=oof
# persistence benchmark: same country and segment in the earlier wave (not usable for new countries)
prev=d[d.year==2021][["iso3","segment","account"]].rename(columns={"account":"prev"})
t=d[d.year==2024].merge(prev,on=["iso3","segment"])
res.append(("Last survey value (benchmark, needs history)","Time split: 2024 vs 2021, same country and segment",mean_absolute_error(t.account,t.prev),r2_score(t.account,t.prev)))
out=pd.DataFrame(res,columns=["model","test","mean_abs_error_pts","r2"]).round(3)
out.to_csv("Analysis/Results/Model Results.csv",index=False); print(out.to_string(index=False))
# importance on the 2024 test set for the boosting model
p=pipe("hgb").fit(X[tr],y[tr])
imp=permutation_importance(p,X[te],y[te],n_repeats=20,random_state=0,scoring="neg_mean_absolute_error")
im=pd.DataFrame({"feature":num+cat,"error_increase_pts":imp.importances_mean}).sort_values("error_increase_pts",ascending=False).round(2)
im.to_csv("Analysis/Results/Feature Importance.csv",index=False); print(im.to_string(index=False))
d.loc[te,"pred_2024"]=preds["hgb"]
d.to_csv("Analysis/Results/Predictions.csv",index=False)
