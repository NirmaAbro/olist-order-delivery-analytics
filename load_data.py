from getpass import getpass
from urllib.parse import quote_plus

import pandas as pd # type: ignore
from sqlalchemy import create_engine, text

"""
Load the Olist CSV files into the MySQL database olist_db.
Run from the olist_project folder:  python load_data.py
"""

DATA = "data/"

password = getpass("MySQL root password (typing is hidden): ")
engine = create_engine(
    f"mysql+pymysql://root:{quote_plus(password)}@127.0.0.1:3306/olist_db?charset=utf8mb4"
)

# ---------------------------------------------------------------- read CSVs
customers = pd.read_csv(DATA + "olist_customers_dataset.csv")
orders = pd.read_csv(DATA + "olist_orders_dataset.csv")
items = pd.read_csv(DATA + "olist_order_items_dataset.csv")
payments = pd.read_csv(DATA + "olist_order_payments_dataset.csv")
reviews = pd.read_csv(DATA + "olist_order_reviews_dataset.csv")
products = pd.read_csv(DATA + "olist_products_dataset.csv")
sellers = pd.read_csv(DATA + "olist_sellers_dataset.csv")
translation = pd.read_csv(DATA + "product_category_name_translation.csv")

# ---------------------------------------------------------------- prepare tables
# CATEGORY: 71 rows from the file + 2 categories missing from the translation file
extra = pd.DataFrame(
    {
        "product_category_name": [
            "portateis_cozinha_e_preparadores_de_alimentos",
            "pc_gamer",
        ],
        "product_category_name_english": [
            "portable_kitchen_food_preparers",
            "pc_gamer",
        ],
    }
)
category = pd.concat([translation, extra], ignore_index=True)

# CUSTOMER: one row per real person
customer = customers[["customer_unique_id"]].drop_duplicates()

# SELLER
seller = sellers.copy()

# PRODUCT: fix the misspelled column names and keep whole numbers (NULL stays NULL)
product = products.rename(
    columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    }
)
for col in [
    "product_name_length", "product_description_length", "product_photos_qty",
    "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
]:
    product[col] = product[col].astype("Int64")

# ORDERS: attach customer_unique_id and the delivery location (from customers.csv)
orders_full = orders.merge(customers, on="customer_id", how="left").rename(
    columns={
        "customer_zip_code_prefix": "delivery_zip_code_prefix",
        "customer_city": "delivery_city",
        "customer_state": "delivery_state",
    }
)
date_cols = [
    "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
    "order_delivered_customer_date", "order_estimated_delivery_date",
]
for col in date_cols:
    orders_full[col] = pd.to_datetime(orders_full[col])
orders_tbl = orders_full[
    ["order_id", "customer_unique_id", "order_status"] + date_cols
    + ["delivery_zip_code_prefix", "delivery_city", "delivery_state"]
]

# ORDER_ITEM, PAYMENT, REVIEW
order_item = items.copy()
order_item["shipping_limit_date"] = pd.to_datetime(order_item["shipping_limit_date"])

payment = payments.copy()

review = reviews.copy()
review["review_creation_date"] = pd.to_datetime(review["review_creation_date"])
review["review_answer_timestamp"] = pd.to_datetime(review["review_answer_timestamp"])

# ---------------------------------------------------------------- load (parents first)
load_order = [
    ("category", category),
    ("customer", customer),
    ("seller", seller),
    ("product", product),
    ("orders", orders_tbl),
    ("order_item", order_item),
    ("payment", payment),
    ("review", review),
]

with engine.begin() as conn:  # empty the tables so the script can be run again
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    for name, _ in reversed(load_order):
        conn.execute(text(f"TRUNCATE TABLE {name}"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

for name, df in load_order:
    df.to_sql(name, engine, if_exists="append", index=False, chunksize=2000, method="multi")
    print(f"Loaded {len(df):>7} rows into {name}")

# ---------------------------------------------------------------- verify
print("\nRows now in the database:")
with engine.connect() as conn:
    for name, _ in load_order:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
        print(f"  {name:<12} {n}")