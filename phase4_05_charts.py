"""
Phase 4, step 5: VISUALIZATION. Creates 6 charts in the folder figures/ and prints the numbers
behind each chart, so you can write the caption and the conclusion for the report.
Reads data/analysis_transformed.csv (created by phase4_04_transform.py)
Run from the olist_project folder:  python phase4_05_charts.py
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
df = pd.read_csv("data/analysis_transformed.csv")
os.makedirs("figures", exist_ok=True)
print("Orders in the analysis set:", len(df))


def save(name):
    plt.tight_layout()
    plt.savefig(f"figures/{name}.png", dpi=200)
    plt.close()
    print(f"-> saved figures/{name}.png\n")


# ---- Figure 2: orders per month ------------------------------------------------
print("FIGURE 2: delivered orders per month")
monthly = df.groupby("purchase_year_month").size()
all_months = pd.period_range(monthly.index.min(), monthly.index.max(), freq="M").strftime("%Y-%m")
monthly = monthly.reindex(all_months, fill_value=0)      # months without any order show as 0
fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(range(len(monthly)), monthly.values, marker="o", color="#4C72B0")
ax.set_xticks(range(0, len(monthly), 2))
ax.set_xticklabels(monthly.index[::2], rotation=45, ha="right")
ax.set_title("Delivered orders per month")
ax.set_xlabel("Purchase month")
ax.set_ylabel("Number of orders")
print("peak month:", monthly.idxmax(), "with", monthly.max(), "orders")
print("first month:", monthly.index[0], " last month:", monthly.index[-1])
save("02_orders_per_month")

# ---- Figure 3: distribution of delivery time ---------------------------------------
print("FIGURE 3: distribution of delivery time")
fig, ax = plt.subplots(figsize=(8, 4))
sns.histplot(df.delivery_days[df.delivery_days <= 60], bins=60, color="#4C72B0", ax=ax)
ax.axvline(df.delivery_days.median(), color="red", linestyle="--",
           label=f"median = {df.delivery_days.median():.0f} days")
ax.axvline(df.delivery_days.mean(), color="orange", linestyle="--",
           label=f"mean = {df.delivery_days.mean():.1f} days")
ax.set_title("Delivery time (orders over 60 days not shown)")
ax.set_xlabel("Days from purchase to delivery")
ax.set_ylabel("Number of orders")
ax.legend()
print("median:", df.delivery_days.median(), " mean:", round(df.delivery_days.mean(), 2),
      " orders over 60 days:", int((df.delivery_days > 60).sum()))
save("03_delivery_time_distribution")

# ---- Figure 4: review scores, on time versus late ------------------------------------
print("FIGURE 4: review scores, on time versus late")
df["score"] = df.review_score.round().astype(int).clip(1, 5)   # some orders have an average of 2 reviews
share = pd.crosstab(df.is_late, df.score, normalize="index") * 100
share.index = ["On time", "Late"]
colors = sns.color_palette("RdYlGn", 5)
ax = share.plot(kind="barh", stacked=True, figsize=(8, 3.5), color=colors)
ax.set_title("Review score distribution: on-time versus late orders")
ax.set_xlabel("Share of orders (%)")
ax.legend(title="Stars", bbox_to_anchor=(1.01, 1), loc="upper left")
for container in ax.containers:
    ax.bar_label(container, labels=[f"{v:.0f}%" if v >= 5 else "" for v in container.datavalues],
                 label_type="center", fontsize=9)
print(share.round(1).to_string())
print("average score:", df.groupby("is_late").review_score.mean().round(2).rename({0: "on time", 1: "late"}).to_dict())
print("orders:", df.is_late.value_counts().rename({0: "on time", 1: "late"}).to_dict())
save("04_review_on_time_vs_late")

# ---- Figure 5: low-review rate by delay ----------------------------------------------
print("FIGURE 5: low-review rate by delay")
labels = ["10+ days\nearly", "<10 days early\nor on time", "1-3 days\nlate",
          "4-7 days\nlate", "8-14 days\nlate", "15+ days\nlate"]
df["delay_group"] = pd.cut(df.delay_days, [-np.inf, -10, 0, 3, 7, 14, np.inf], labels=labels)
g = df.groupby("delay_group", observed=True).agg(orders=("low_review", "size"),
                                                  low_review_pct=("low_review", lambda s: 100 * s.mean()))
fig, ax = plt.subplots(figsize=(9, 4.5))
bars = ax.bar(g.index.astype(str), g.low_review_pct, color=sns.color_palette("YlOrRd", len(g)))
for b, n, pct in zip(bars, g.orders, g.low_review_pct):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5, f"{pct:.0f}%\nn={n:,}",
            ha="center", va="bottom", fontsize=9)
ax.set_ylim(0, 100)
ax.set_title("Share of low reviews (1-2 stars) by delivery delay")
ax.set_ylabel("Low reviews (%)")
ax.set_xlabel("Delivery compared with the promised date")
print(g.round(1).to_string())
save("05_low_review_by_delay")

# ---- Figure 6: delivery time by region --------------------------------------------------
print("FIGURE 6: delivery time by region")
order = df.groupby("region").delivery_days.median().sort_values().index
fig, ax = plt.subplots(figsize=(8, 4.5))
sns.boxplot(data=df, x="region", y="delivery_days", order=order, showfliers=False,
            hue="region", palette="Blues", legend=False, ax=ax)
counts = df.region.value_counts()
ax.set_xticks(range(len(order)))
ax.set_xticklabels([f"{r}\n(n={counts[r]:,})" for r in order])
ax.set_title("Delivery time by region (outliers hidden)")
ax.set_xlabel("")
ax.set_ylabel("Days from purchase to delivery")
print(df.groupby("region").delivery_days.agg(["median", "mean", "count"]).round(1).loc[order].to_string())
save("06_delivery_time_by_region")

# ---- Figure 7: correlation heatmap ------------------------------------------------------
print("FIGURE 7: Spearman correlations")
cols = ["review_score", "delivery_days", "delay_days", "estimated_days",
        "items_value", "freight_total", "payment_total", "items_count"]
corr = df[cols].corr(method="spearman")
fig, ax = plt.subplots(figsize=(8, 6.5))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, ax=ax)
ax.set_title("Spearman correlation between variables")
print(corr.round(2).to_string())
save("07_correlation_heatmap")
print("Done. Keep the numbers above: they are the evidence for your conclusions.")