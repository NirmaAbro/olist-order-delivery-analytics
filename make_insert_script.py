"""
Generate 03_insert_sample_data.sql: a complete SQL script that creates the database
olist_sample, creates the 8 tables and fills them using INSERT INTO statements.

It reads from your existing database olist_db, takes a random sample of orders and
copies ALL related rows, so every foreign key still works.

Run from the olist_project folder (01_create_schema.sql must be in the same folder):
    python make_insert_script.py
"""
from datetime import datetime
from decimal import Decimal
from getpass import getpass
from urllib.parse import quote_plus

import numpy as np
import pandas as pd
from sqlalchemy import create_engine

SAMPLE_ORDERS = 1500        # number of orders in the sample
SEED = 42                   # same seed = same sample every time
BATCH = 200                 # rows per INSERT statement
OUT_FILE = "03_insert_sample_data.sql"
NEW_DB = "olist_sample"


def lit(v):
    """Turn a Python value into a SQL literal."""
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return "NULL"
    if isinstance(v, (pd.Timestamp, datetime)):
        return "'" + v.strftime("%Y-%m-%d %H:%M:%S") + "'"
    if isinstance(v, (bool, np.bool_)):
        return "1" if v else "0"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating, Decimal)):
        f = float(v)
        return str(int(f)) if f == int(f) else repr(f)
    s = (str(v).replace("\\", "\\\\").replace("'", "''")
         .replace("\r", "\\r").replace("\n", "\\n"))
    return "'" + s + "'"


def inserts(table, df):
    cols = ", ".join(df.columns)
    out = [f"-- {table}: {len(df)} rows\n"]
    for i in range(0, len(df), BATCH):
        chunk = df.iloc[i:i + BATCH]
        rows = ",\n".join(
            "    (" + ", ".join(lit(v) for v in row) + ")"
            for row in chunk.itertuples(index=False, name=None)
        )
        out.append(f"INSERT INTO {table} ({cols}) VALUES\n{rows};\n")
    return "\n".join(out) + "\n"


password = getpass("MySQL root password (typing is hidden): ")
engine = create_engine(
    f"mysql+pymysql://root:{quote_plus(password)}@127.0.0.1:3306/olist_db?charset=utf8mb4"
)
q = lambda t: pd.read_sql(f"SELECT * FROM {t}", engine)

# --- sample orders, then every row that belongs to them
orders = q("orders").sort_values("order_id")
orders = orders.sample(n=min(SAMPLE_ORDERS, len(orders)), random_state=SEED).sort_values("order_id")
ids = set(orders.order_id)

customer = q("customer")
customer = customer[customer.customer_unique_id.isin(orders.customer_unique_id)].sort_values("customer_unique_id")

order_item = q("order_item")
order_item = order_item[order_item.order_id.isin(ids)].sort_values(["order_id", "order_item_id"])

payment = q("payment")
payment = payment[payment.order_id.isin(ids)].sort_values(["order_id", "payment_sequential"])

review = q("review")
review = review[review.order_id.isin(ids)].sort_values(["review_id", "order_id"])

product = q("product")
product = product[product.product_id.isin(order_item.product_id)].sort_values("product_id")

seller = q("seller")
seller = seller[seller.seller_id.isin(order_item.seller_id)].sort_values("seller_id")

category = q("category").sort_values("product_category_name")   # all 73, it is small

# --- table definitions copied from 01_create_schema.sql
schema = open("01_create_schema.sql", encoding="utf-8").read()
start = schema.index("-- 1. CATEGORY")
end = schema.index("-- Verification")
tables_sql = schema[start:end]

header = f"""-- =====================================================================
-- Olist E-Commerce Management System
-- Phase 3: create database, create tables and insert SAMPLE data with INSERT INTO
-- Sample: {len(orders)} random orders (seed {SEED}) with all their related rows
-- =====================================================================

DROP DATABASE IF EXISTS {NEW_DB};
CREATE DATABASE {NEW_DB}
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE {NEW_DB};

"""

load_order = [("category", category), ("customer", customer), ("seller", seller),
              ("product", product), ("orders", orders), ("order_item", order_item),
              ("payment", payment), ("review", review)]

body = "-- ---------------------------------------------------------------------\n"
body += "-- INSERT INTO statements (parent tables first)\n"
body += "-- ---------------------------------------------------------------------\n\n"
body += "".join(inserts(name, df) for name, df in load_order)

footer = "-- ---------------------------------------------------------------------\n"
footer += "-- Verification: rows per table\n"
footer += "-- ---------------------------------------------------------------------\n"
footer += "\nUNION ALL\n".join(f"SELECT '{n}' AS table_name, COUNT(*) AS total_rows FROM {n}" for n, _ in load_order) + ";\n"

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(header + tables_sql + body + footer)

print(f"Written {OUT_FILE}")
for name, df in load_order:
    print(f"  {name:<12} {len(df)} rows")