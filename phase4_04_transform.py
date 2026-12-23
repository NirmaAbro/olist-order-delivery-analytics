"""
Phase 4, step 4: TRANSFORMATION (derived features, encoding, scaling).
Reads  data/analysis_delivered.csv   (created by phase4_03_clean.py)
Writes data/analysis_transformed.csv (readable features, not scaled)
       data/model_ready.csv          (numeric, encoded and scaled: used for machine learning)
Run from the olist_project folder:  python phase4_04_transform.py
Needs:  pip install scikit-learn
"""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

df = pd.read_csv(
    "data/analysis_delivered.csv",
    parse_dates=["order_purchase_timestamp", "order_delivered_customer_date",
                 "order_estimated_delivery_date"],
)
print("Rows:", len(df))

# 1. DERIVED FEATURES ----------------------------------------------------
purchase_day = df.order_purchase_timestamp.dt.normalize()
df["is_late"] = (df.delay_days > 0).astype(int)                       # 1 = arrived after the promised date
df["estimated_days"] = (df.order_estimated_delivery_date - purchase_day).dt.days   # promised delivery time
df["purchase_year"] = df.order_purchase_timestamp.dt.year
df["purchase_month"] = df.order_purchase_timestamp.dt.month
df["purchase_year_month"] = df.order_purchase_timestamp.dt.strftime("%Y-%m")
df["purchase_weekday"] = df.order_purchase_timestamp.dt.dayofweek     # 0 = Monday
df["freight_ratio"] = (df.freight_total / df.items_value).replace([np.inf, -np.inf], np.nan)
df["low_review"] = (df.review_score <= 2).astype(int)                 # target for the ML model
df["satisfaction"] = pd.cut(df.review_score, bins=[0, 2, 3, 5],
                            labels=["low (1-2)", "neutral (3)", "high (4-5)"])

# 2. REGION (27 states are too many categories, so group them into 5 regions) ------
regions = {
    "North": ["AC", "AP", "AM", "PA", "RO", "RR", "TO"],
    "Northeast": ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Central-West": ["DF", "GO", "MT", "MS"],
    "Southeast": ["ES", "MG", "RJ", "SP"],
    "South": ["PR", "RS", "SC"],
}
state_to_region = {s: r for r, states in regions.items() for s in states}
df["region"] = df.delivery_state.map(state_to_region)
print("States without a region:", df.region.isna().sum())

# 3. LOG TRANSFORMATION (the money and time columns are strongly skewed) ----------------
for col in ["delivery_days", "items_value", "freight_total", "payment_total"]:
    df[f"log_{col}"] = np.log1p(df[col])

df.to_csv("data/analysis_transformed.csv", index=False)

# 4. ENCODING + SCALING for machine learning --------------------------------------
region_dummies = pd.get_dummies(df.region, prefix="region", dtype=int)   # one-hot encoding
scale_cols = ["log_delivery_days", "delay_days", "estimated_days", "log_items_value",
              "log_freight_total", "log_payment_total", "items_count", "freight_ratio"]
X_num = df[scale_cols].copy()
X_num["freight_ratio"] = X_num["freight_ratio"].fillna(X_num["freight_ratio"].median())
scaled = pd.DataFrame(StandardScaler().fit_transform(X_num),
                      columns=[c + "_z" for c in scale_cols], index=df.index)   # mean 0, std 1

model = pd.concat([df[["order_id", "is_late", "purchase_month"]], scaled, region_dummies,
                   df[["low_review"]]], axis=1)
model.to_csv("data/model_ready.csv", index=False)

# 5. SUMMARY ------------------------------------------------------------------
print("\nNew columns in analysis_transformed.csv:")
new_cols = ["is_late", "estimated_days", "purchase_year", "purchase_month", "purchase_year_month",
            "purchase_weekday", "freight_ratio", "low_review", "satisfaction", "region",
            "log_delivery_days", "log_items_value", "log_freight_total", "log_payment_total"]
print(df[new_cols].head().to_string())

print("\nShare of late orders (%):", round(100 * df.is_late.mean(), 2))
print("Share of low reviews (1-2 stars, %):", round(100 * df.low_review.mean(), 2))
print("\nOrders per region:")
print(df.region.value_counts().to_string())
print("\nLow review rate (%) by delivery status:")
print((100 * df.groupby("is_late").low_review.mean()).round(2).rename({0: "on time", 1: "late"}).to_string())
print("\nSpearman correlation of review_score with:")
for c in ["delay_days", "delivery_days", "estimated_days", "items_value", "freight_total"]:
    print(f"  {c:<16} {df.review_score.corr(df[c], method='spearman'):+.3f}")
print("\nmodel_ready.csv shape:", model.shape)
print("Columns:", list(model.columns))
print("Mean / std of scaled columns (should be about 0 / 1):")
print(scaled.agg(["mean", "std"]).round(3).T.to_string())