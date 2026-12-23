"""
Phase 4, step 6 (optional extension): MACHINE LEARNING.
Question: can we identify orders that will receive a LOW review (1-2 stars)?
Reads  data/model_ready.csv   (created by phase4_04_transform.py)
Writes figures/08_roc_curves.png, figures/09_feature_importance.png, data/model_results.csv
Run from the olist_project folder:  python phase4_06_model.py
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score,
                             RocCurveDisplay)
from sklearn.model_selection import train_test_split

m = pd.read_csv("data/model_ready.csv")
target = "low_review"

# payment_total is dropped because it is almost identical to items_value (correlation 0.99)
all_features = [c for c in m.columns if c not in ("order_id", target, "log_payment_total_z")]
# these three are only known AFTER the order has been delivered
after_delivery = ["is_late", "log_delivery_days_z", "delay_days_z"]
order_time_features = [c for c in all_features if c not in after_delivery]

train, test = train_test_split(m, test_size=0.2, stratify=m[target], random_state=42)
print(f"Train: {len(train)} orders   Test: {len(test)} orders")
print(f"Low reviews: {100 * m[target].mean():.2f}% of all orders (class imbalance)\n")


def run(name, model, feats):
    model.fit(train[feats], train[target])
    pred = model.predict(test[feats])
    proba = model.predict_proba(test[feats])[:, 1]
    y = test[target]
    row = {"model": name, "features": len(feats),
           "accuracy": accuracy_score(y, pred),
           "precision": precision_score(y, pred, zero_division=0),
           "recall": recall_score(y, pred, zero_division=0),
           "f1": f1_score(y, pred, zero_division=0),
           "roc_auc": roc_auc_score(y, proba),
           "pr_auc": average_precision_score(y, proba)}
    return row, model, pred, proba


results, probas = [], {}
specs = [
    ("Baseline: always 'not low'", DummyClassifier(strategy="most_frequent"), all_features),
    ("Logistic regression, order-time features only",
     LogisticRegression(class_weight="balanced", max_iter=1000), order_time_features),
    ("Logistic regression, all features",
     LogisticRegression(class_weight="balanced", max_iter=1000), all_features),
    ("Random forest, all features",
     RandomForestClassifier(n_estimators=200, min_samples_leaf=20, class_weight="balanced_subsample",
                            n_jobs=-1, random_state=42), all_features),
]
fitted = {}
for name, model, feats in specs:
    row, fm, pred, proba = run(name, model, feats)
    results.append(row)
    probas[name] = proba
    fitted[name] = (fm, pred, feats)

res = pd.DataFrame(results)
res.to_csv("data/model_results.csv", index=False)
pd.set_option("display.width", 220, "display.max_colwidth", 50)
print("RESULTS ON THE TEST SET")
print(res.round(3).to_string(index=False))

# confusion matrix of the random forest
rf, rf_pred, _ = fitted["Random forest, all features"]
tn, fp, fn, tp = confusion_matrix(test[target], rf_pred).ravel()
print("\nConfusion matrix of the random forest (test set):")
print(f"  correctly found low reviews (true positives):   {tp}")
print(f"  low reviews we missed (false negatives):        {fn}")
print(f"  false alarms (false positives):                 {fp}")
print(f"  correctly left alone (true negatives):          {tn}")

# ROC curves
fig, ax = plt.subplots(figsize=(7, 5.5))
for name, proba in probas.items():
    if name.startswith("Baseline"):
        continue
    RocCurveDisplay.from_predictions(test[target], proba, name=name, ax=ax)
ax.plot([0, 1], [0, 1], "k--", label="Random guess")
ax.set_xlabel("False positive rate (share of other orders wrongly flagged)")
ax.set_ylabel("True positive rate (share of low reviews found)")
ax.set_title("ROC curves: predicting low reviews (1-2 stars)")
ax.legend(fontsize=8, loc="lower right")
plt.tight_layout()
plt.savefig("figures/08_roc_curves.png", dpi=200)
plt.close()

# feature importance of the random forest
imp = pd.Series(rf.feature_importances_, index=all_features).sort_values().tail(12)
fig, ax = plt.subplots(figsize=(8, 5))
imp.plot.barh(ax=ax, color="#4C72B0")
ax.set_title("Random forest: 12 most important features\n(_z = standardized, log_ = log scale)")
ax.set_xlabel("Importance")
plt.tight_layout()
plt.savefig("figures/09_feature_importance.png", dpi=200)
plt.close()
print("\nTop features:")
print(imp.sort_values(ascending=False).round(3).to_string())
print("\nSaved figures/08_roc_curves.png and figures/09_feature_importance.png")