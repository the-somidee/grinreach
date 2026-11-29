"""Does the 'more pollution, fewer accounts' pattern survive controlling for development level?
Run from the submission folder: python3 "Analysis/Environment Controls.py"
Country-level only. Bootstrap over countries for the intervals."""
import pandas as pd, numpy as np, json
rng=np.random.default_rng(1)
d=pd.read_csv("Data/Clean/Analysis Table.csv"); d["segment"]=d.group+": "+d.group2
d["lgdp"]=np.log(d.gdp_per_capita_ppp); d["lco2"]=np.log(d.co2_per_capita); d["lci"]=np.log(d.co2_per_capita/(d.gdp_per_capita_ppp/1000))
a=d[(d.year==2024)&(d.segment=="all: all")].dropna(subset=["account","lgdp","internet_users","co2_per_capita","pm25"]).copy()
a["pressure"]=((a.lci.rank(pct=True)+a.pm25.rank(pct=True))/2*100)
def ols(y,X):
    X=np.column_stack([np.ones(len(X)),X]); b=np.linalg.lstsq(X,y,rcond=None)[0]; return b
def boot(y,X,k=0,n=2000):
    cs=len(y); out=[]
    for _ in range(n):
        i=rng.integers(0,cs,cs); out.append(ols(y[i],X[i])[k+1])
    return np.percentile(out,[2.5,97.5])
rows=[]
def add(label,y,X,k,scale,unit,n):
    b=ols(y,X)[k+1]; lo,hi=boot(y,X,k); rows.append({"model":label,"effect":round(b*scale,2),"low":round(lo*scale,2),"high":round(hi*scale,2),"unit":unit,"countries":n})
y=a.account.values
add("Pressure score only",y,a[["pressure"]].values,0,10,"points of account ownership per +10 on the pressure score",len(a))
add("Pressure score, controlling for income per person and internet use",y,a[["pressure","lgdp","internet_users"]].values,0,10,"points of account ownership per +10 on the pressure score",len(a))
# change over time, 2017 to 2024, same country
w=d[(d.segment=="all: all")&d.year.isin([2017,2024])].pivot(index="iso3",columns="year",values=["account","lgdp","lco2","pm25","internet_users"]).dropna()
dy=(w[("account",2024)]-w[("account",2017)]).values
dco2=(w[("lco2",2024)]-w[("lco2",2017)]).values; dgdp=(w[("lgdp",2024)]-w[("lgdp",2017)]).values; dint=(w[("internet_users",2024)]-w[("internet_users",2017)]).values
add("Change 2017 to 2024: CO2 per person growth only",dy,dco2.reshape(-1,1),0,0.1,"points of account growth per +10% CO2 per person",len(dy))
add("Change 2017 to 2024: CO2 per person growth, controlling for income and internet growth",dy,np.column_stack([dco2,dgdp,dint]),0,0.1,"points of account growth per +10% CO2 per person",len(dy))
R=pd.DataFrame(rows); R["clear"]=np.where((R.low>0)|(R.high<0),"Yes","No clear effect")
print(R.to_string(index=False)); R.to_csv("Analysis/Results/Environment Controls.csv",index=False)
