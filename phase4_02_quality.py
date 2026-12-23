"""
Phase 4, step 2: DATA QUALITY ASSESSMENT (nothing is changed or deleted here).
Reads data/order_analysis_raw.csv, which phase4_01_load.py created.
Run from the olist_project folder:  python phase4_02_quality.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv(
    "data/order_analysis_raw.csv",
    parse_dates=["order_purchase_timestamp", "order_delivered_customer_date",
                 "order_estimated_delivery_date"],
)
n = len(df)
print("=" * 60, f"\nROWS: {n}\n", "=" * 60, sep="")

# 1. MISSING VALUES -------------------------------------------------------
print("\n1. MISSING VALUES")
miss = df.isna().sum()
miss = miss[miss > 0].sort_values(ascending=False)
print(pd.DataFrame({"missing": miss, "percent": (100 * miss / n).round(2)}).to_string())

print("\n   Missing delivery date, by order status:")
print(df.groupby("order_status")["order_delivered_customer_date"]
        .apply(lambda s: s.isna().sum()).rename("no_delivery_date").to_string())

# 2. DUPLICATES -----------------------------------------------------------
print("\n2. DUPLICATES")
print("   duplicated order_id:", df.order_id.duplicated().sum())
print("   fully duplicated rows:", df.duplicated().sum())

# 3. INCONSISTENCIES ------------------------------------------------------
print("\n3. INCONSISTENCIES")
delivered = df.order_status == "delivered"
has_date = df.order_delivered_customer_date.notna()
print("   status 'delivered' but no delivery date:", (delivered & ~has_date).sum())
print("   status NOT 'delivered' but has delivery date:", (~delivered & has_date).sum())
print("   delivery date before purchase date:",
      (df.order_delivered_customer_date < df.order_purchase_timestamp).sum())
print("   estimated date before purchase day:",
      (df.order_estimated_delivery_date < df.order_purchase_timestamp.dt.normalize()).sum())

# payment total should be about items + freight (differences come from vouchers, rounding)
gap = (df.payment_total - (df.items_value + df.freight_total)).abs()
print("   payment differs from items+freight by more than 1.00:", (gap > 1).sum(),
      f"(of {gap.notna().sum()} orders that have both)")

# 4. INVALID VALUES -------------------------------------------------------
print("\n4. INVALID OR SUSPICIOUS VALUES")
print("   review_score outside 1-5:", (~df.review_score.dropna().between(1, 5)).sum())
print("   items_value <= 0:", (df.items_value <= 0).sum())
print("   payment_total == 0:", (df.payment_total == 0).sum())
print("   freight_total == 0:", (df.freight_total == 0).sum())
print("   delivery_days == 0 (same-day):", (df.delivery_days == 0).sum())
print("   delivery_days > 60:", (df.delivery_days > 60).sum())

# 5. OUTLIERS (IQR rule: below Q1-1.5*IQR or above Q3+1.5*IQR) -------------
print("\n5. OUTLIERS (IQR rule)")
rows = []
for col in ["delivery_days", "delay_days", "items_value", "freight_total", "payment_total"]:
    s = df[col].dropna()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    low, high = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    rows.append({"column": col, "lower_fence": round(low, 1), "upper_fence": round(high, 1),
                 "below": int((s < low).sum()), "above": int((s > high).sum()),
                 "percent_outliers": round(100 * ((s < low) | (s > high)).mean(), 2),
                 "min": s.min(), "max": s.max()})
print(pd.DataFrame(rows).to_string(index=False))

# 6. FIGURE FOR THE REPORT ------------------------------------------------
os.makedirs("figures", exist_ok=True)
fig, ax = plt.subplots(figsize=(8, 4))
miss.sort_values().plot.barh(ax=ax, color="#4C72B0")
ax.set_title("Missing values per column (full dataset, 99,441 orders)")
ax.set_xlabel("Number of missing values")
for i, v in enumerate(miss.sort_values()):
    ax.text(v, i, f" {v:,}", va="center")
ax.set_xlim(0, miss.max() * 1.12)
plt.tight_layout()
plt.savefig("figures/01_missing_values.png", dpi=200)
print("\nSaved figures/01_missing_values.png")