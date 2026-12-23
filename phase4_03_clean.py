"""
Phase 4, step 3: CLEANING. Every decision is logged so it can be copied into the report.
Reads  data/order_analysis_raw.csv   (never modified)
Writes data/order_analysis_clean.csv (all 99,441 orders, with fixes and flags)
       data/analysis_delivered.csv   (the orders used for delivery / review analysis)
       data/cleaning_log.csv         (one line per decision)
Run from the olist_project folder:  python phase4_03_clean.py
"""
import pandas as pd

df = pd.read_csv(
    "data/order_analysis_raw.csv",
    parse_dates=["order_purchase_timestamp", "order_delivered_customer_date",
                 "order_estimated_delivery_date"],
)
n0 = len(df)
log = []


def note(problem, rows, decision, reason):
    log.append({"problem": problem, "rows_affected": int(rows),
                "decision": decision, "reason": reason})


delivered = df.order_status == "delivered"
has_date = df.order_delivered_customer_date.notna()

# 1. Duplicates ------------------------------------------------------------
dups = df.order_id.duplicated().sum()
df = df.drop_duplicates(subset="order_id")
note("Duplicated order_id", dups, "Drop duplicates (none found)",
     "order_id is the primary key")

# 2. Flags (the original values are kept, problems are only marked) ---------
df["flag_delivered_no_date"] = (df.order_status == "delivered") & df.order_delivered_customer_date.isna()
df["flag_notdelivered_has_date"] = (df.order_status != "delivered") & df.order_delivered_customer_date.notna()
df["flag_no_items"] = df.items_count.isna()
df["flag_no_review"] = df.review_score.isna()
df["flag_payment_invalid"] = df.payment_total.isna() | (df.payment_total == 0)
df["flag_extreme_delivery"] = df.delivery_days > 60
df["flag_payment_mismatch"] = (df.payment_total - (df.items_value + df.freight_total)).abs() > 1

note("Missing delivery date, order not delivered yet",
     ((df.order_status != "delivered") & df.order_delivered_customer_date.isna()).sum(),
     "Keep as missing (NaN); delivery metrics are analysed only for delivered orders",
     "Orders that are canceled, shipped or unavailable have no delivery date; filling it would invent deliveries")
note("Status 'delivered' but no delivery date", df.flag_delivered_no_date.sum(),
     "Flag and exclude from the analysis set",
     "Delivery time cannot be computed and the record is contradictory")
note("Status not 'delivered' but has a delivery date", df.flag_notdelivered_has_date.sum(),
     "Flag and exclude from the analysis set",
     "Contradictory record (for example canceled but delivered)")

# 3. Orders without items: zero items, zero value --------------------------
for col in ["items_count", "items_value", "freight_total"]:
    df[col] = df[col].fillna(0)
note("Orders with no items (missing items_count, items_value, freight_total)",
     df.flag_no_items.sum(), "Fill with 0",
     "No item rows means zero items and zero value; this is logic, not estimation")

# 4. Missing reviews -------------------------------------------------------
note("Orders without a review score", df.flag_no_review.sum(),
     "Keep as missing; exclude only from review analysis",
     "Customers did not review; imputing a score would invent opinions")

# 5. Invalid payments ------------------------------------------------------
note("Missing or zero payment_total", df.flag_payment_invalid.sum(),
     "Flag and exclude from the analysis set",
     "A real payment cannot be zero; only a handful of rows")
note("Payment differs from items + freight by more than 1.00", df.flag_payment_mismatch.sum(),
     "Keep and flag", "Vouchers, installment interest and rounding can explain the gap")

# 6. Outliers --------------------------------------------------------------
note("Extreme delivery time (more than 60 days)", df.flag_extreme_delivery.sum(),
     "Keep and flag; use medians and log scale",
     "Plausible real delays; deleting them would hide the problem we want to study")
out_mask = pd.Series(False, index=df.index)
for col in ["items_value", "freight_total", "payment_total"]:
    s = df.loc[df.items_count > 0, col].dropna()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    out_mask |= df[col] > q3 + 1.5 * (q3 - q1)
df["flag_value_outlier"] = out_mask
note("High items_value, freight_total or payment_total (above the IQR upper fence)",
     out_mask.sum(), "Keep and flag; use log transformation in the next step",
     "Expensive orders are real; values are skewed, not wrong")

# 7. Analysis set ----------------------------------------------------------
ok = ((df.order_status == "delivered")
      & df.order_delivered_customer_date.notna()
      & df.review_score.notna()
      & ~df.flag_payment_invalid)
analysis = df[ok].copy()
note("Rows kept for the delivery / review analysis", len(analysis),
     "Delivered orders with a delivery date, a review and a valid payment",
     f"{len(analysis)} of {n0} orders ({100 * len(analysis) / n0:.1f}%)")

df.to_csv("data/order_analysis_clean.csv", index=False)
analysis.to_csv("data/analysis_delivered.csv", index=False)
pd.DataFrame(log).to_csv("data/cleaning_log.csv", index=False)

# 8. Report ----------------------------------------------------------------
pd.set_option("display.max_colwidth", 70, "display.width", 200)
print(f"Rows before: {n0}   Rows in clean file: {len(df)}   Rows in analysis set: {len(analysis)}\n")
print(pd.DataFrame(log)[["problem", "rows_affected", "decision"]].to_string(index=False))
print("\nMissing values left in the clean file:")
left = df.isna().sum()
print(left[left > 0].to_string())
print("\nMissing values in the analysis set:", int(analysis[[
    "delivery_days", "delay_days", "review_score", "payment_total"]].isna().sum().sum()))