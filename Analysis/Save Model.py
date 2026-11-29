"""Saves the chosen model (gradient boosting, the same settings as Model.py) as a file anyone can load.
It is trained on every year and country in the clean table, so it can score a country or group it has not seen.
Its tested accuracy comes from Model.py: 8.8 points on 2024 when trained to 2021, 11.4 points on unseen countries.
Run from the submission folder after Model.py: python3 "Analysis/Save Model.py"

Load it with the same scikit-learn version (see requirements.txt):
    import joblib, pandas as pd, numpy as np
    m = joblib.load("Analysis/Model/Account Ownership Model.joblib")
    # X needs the columns in the model card, with gdp_per_capita_ppp already logged
    m.predict(X)   # predicted % of adults with an account
"""
import json, os
import joblib, numpy as np, pandas as pd, sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

d = pd.read_csv("Data/Clean/Analysis Table.csv")
d = d[d.account.notna()].copy()
d["segment"] = d.group + ": " + d.group2
num = ["year", "co2_per_capita", "pm25", "farmland_pct", "electricity_access", "renewable_share",
       "gdp_per_capita_ppp", "urban_pct", "internet_users", "literacy"]
cat = ["segment", "income_group", "region"]
d["gdp_per_capita_ppp"] = np.log(d.gdp_per_capita_ppp)
X, y = d[num + cat], d.account

pre = ColumnTransformer([("n", "passthrough", num),
                         ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat)])
model = Pipeline([("p", pre), ("m", HistGradientBoostingRegressor(max_depth=4, learning_rate=0.06,
                                                                  max_iter=300, random_state=0))]).fit(X, y)

os.makedirs("Analysis/Model", exist_ok=True)
joblib.dump(model, "Analysis/Model/Account Ownership Model.joblib")

tests = pd.read_csv("Analysis/Results/Model Results.csv")
tests = tests[tests.model == "Gradient boosting"][["test", "mean_abs_error_pts", "r2"]].to_dict("records")
card = {
    "name": "GrinReach account ownership model",
    "predicts": "share of adults (%) with an account at a bank, other financial institution or mobile money provider",
    "model": "scikit-learn HistGradientBoostingRegressor (max_depth 4, learning_rate 0.06, 300 iterations, random_state 0) after one-hot encoding of the category columns",
    "trained_on": f"{len(d)} country and group rows, Global Findex survey years {sorted(d.year.unique().tolist())}, {d.iso3.nunique()} economies",
    "numeric_inputs": num,
    "category_inputs": cat,
    "input_notes": "gdp_per_capita_ppp must be the natural log of GDP per person (PPP). segment is group + ': ' + group2 as in Data/Clean/Analysis Table.csv. Missing numeric values are allowed.",
    "tested_accuracy_from_Model.py": tests,
    "limits": "Country and group level, not individuals. 90% prediction range about plus or minus 26 points. Structural features only, so it shows where access lags what is typical, not why.",
    "scikit_learn_version": sklearn.__version__,
}
with open("Analysis/Model/Model Card.json", "w") as f:
    json.dump(card, f, indent=2)

# check the saved file loads and gives the same predictions
again = joblib.load("Analysis/Model/Account Ownership Model.joblib")
assert np.allclose(again.predict(X), model.predict(X))
print(f"Saved model and card. Fit on all rows: mean miss {np.mean(np.abs(model.predict(X) - y)):.2f} points (in-sample, not a test).")
