# src/predict.py — Week 13: Operation The Model
# Which case attributes predict a Dallas murder staying unsolved? Three models, test scores only.
# Run from the repo root, after python -m src.fetch_city:  python -m src.predict

# sqlite3 opens case.db; pandas reads SQL answers straight into a DataFrame (week 11).
import sqlite3
import pandas as pd
# train_test_split: the honesty split. The three models are the ones on slides 4 and 6.
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neural_network import MLPClassifier
# make_pipeline chains steps; StandardScaler puts every column on the same scale first,
# so logistic coefficients can be compared and the MLP trains properly.
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# Option B from the handout: case.db. The WaPo file can't be used for this —
# victim age, sex and race are "Unknown" on all 1,567 Dallas rows.
con = sqlite3.connect("data/case.db")
c = pd.read_sql("""SELECT incidentnum, servyr, month1, premise, division, status, lat, lon
                   FROM incidents""", con)
con.close()

# A few incidents have one row per victim. Keep one row per incident, or the same case
# could land in train AND test — the model would be graded on a case it already saw.
c = c.drop_duplicates(subset="incidentnum")
# No location = can't use lat/lon. Drop those rows and say how many went (week 10's rule).
before = len(c)
c = c.dropna(subset=["lat", "lon"])
print(f"dropped {before - len(c)} incidents with no coordinates")

# The target. Open or Suspended = unsolved (1). Any kind of clearance = solved (0).
# .isin() gives True/False per row; .astype(int) turns that into 1/0.
c["unsolved"] = c["status"].isin(["Open", "Suspended"]).astype(int)

# Features: when (year, month), where (division, lat/lon), what kind of place (premise).
# status is NOT a feature — it IS the answer. Putting it in would be target leakage.
# get_dummies turns each text column into 0/1 columns, e.g. division_SOUTHEAST.
X = pd.get_dummies(c[["servyr", "month1", "premise", "division", "lat", "lon"]],
                   columns=["month1", "premise", "division"], drop_first=True)
y = c["unsolved"]
# How many rows survived, and the base rate of unsolved.
print(X.shape, round(y.mean(), 3))

# 75% to train, 25% held out. random_state=42 makes the split the same on every machine.
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)

# The three models from the slides. max_depth=4 keeps the tree small enough to read.
models = {
    "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
    "tree":     DecisionTreeClassifier(max_depth=4, random_state=42),
    "mlp":      make_pipeline(StandardScaler(),
                              MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=500, random_state=42)),
}

# Train each one, then score it on BOTH sets. Train is printed only to show overfitting —
# the test score is the only one we quote.
results = []
for name in models:
    m = models[name]
    m.fit(X_tr, y_tr)
    results.append({"model": name, "train": m.score(X_tr, y_tr), "test": m.score(X_te, y_te)})
print(pd.DataFrame(results).round(3))
# Always print this next to the scores: what you'd get by guessing the bigger group every time.
print("baseline (always predict majority):", round(max(y_te.mean(), 1 - y_te.mean()), 3))

# Logistic coefficients: the columns were scaled, so size and sign compare across features.
# Positive = associated with unsolved, negative = associated with solved.
logit = models["logistic"].named_steps["logisticregression"]
coefs = pd.Series(logit.coef_[0], index=X.columns).sort_values()
print()
print("LOGISTIC — most associated with SOLVED:")
print(coefs.head(5).round(3))
print("LOGISTIC — most associated with UNSOLVED:")
print(coefs.tail(5).round(3))

# Tree importances: how much each column helped the tree's splits (they add up to 1).
tree = models["tree"]
imp = pd.Series(tree.feature_importances_, index=X.columns).sort_values(ascending=False)
print()
print("TREE — top 10 importances:")
print(imp.head(10).round(3))
# Week 14's Model tab reads this file.
imp.to_csv("reports/feature_importances.csv", header=["importance"])
print("saved: reports/feature_importances.csv")
