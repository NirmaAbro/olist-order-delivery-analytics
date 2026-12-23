from getpass import getpass
from urllib.parse import quote_plus
import pandas as pd
from sqlalchemy import create_engine

password = getpass("MySQL root password (typing is hidden): ")
engine = create_engine(
    f"mysql+pymysql://root:{quote_plus(password)}@127.0.0.1:3306/olist_db?charset=utf8mb4"
)

df = pd.read_sql(
    "SELECT * FROM v_order_analysis", engine,
    parse_dates=["order_purchase_timestamp", "order_delivered_customer_date",
                 "order_estimated_delivery_date"],
)

num_cols = ["delivery_days", "delay_days", "items_count", "items_value",
            "freight_total", "payment_total", "review_score"]
df[num_cols] = df[num_cols].apply(pd.to_numeric)

df.to_csv("data/order_analysis_raw.csv", index=False)

print("Shape:", df.shape)
print("\nColumn types:\n", df.dtypes)
print("\nFirst 5 rows:\n", df.head().to_string())
print("\nMissing values per column:\n", df.isna().sum())
print("\nDuplicated order_id:", df.order_id.duplicated().sum())
print("\nSummary statistics:\n", df.describe().T.to_string())
