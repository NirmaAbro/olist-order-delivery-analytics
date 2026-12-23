"""
Generate 03_insert_full_data.sql: ONE complete SQL script that
  1. creates the database olist_db and its 8 tables, and
  2. fills ALL rows with INSERT INTO statements (about 550,000 rows).

It reads the data from your current olist_db, so run it BEFORE you run the script.
Run from the olist_project folder (01_create_schema.sql must be in the same folder):
    python make_insert_script_full.py
"""
from datetime import datetime
from decimal import Decimal
from getpass import getpass
from urllib.parse import quote_plus

import numpy as np
import pandas as pd
from sqlalchemy import create_engine

BATCH = 1000                       # rows per INSERT statement
OUT_FILE = "03_insert_full_data.sql"
DB_NAME = "olist_db"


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


def write_inserts(f, table, df):
    cols = ", ".join(df.columns)
    f.write(f"-- {table}: {len(df)} rows\n")
    for i in range(0, len(df), BATCH):
        chunk = df.iloc[i:i + BATCH]
        rows = ",\n".join(
            "    (" + ", ".join(lit(v) for v in row) + ")"
            for row in chunk.itertuples(index=False, name=None)
        )
        f.write(f"INSERT INTO {table} ({cols}) VALUES\n{rows};\n")
    f.write("COMMIT;\n\n")


password = getpass("MySQL root password (typing is hidden): ")
engine = create_engine(
    f"mysql+pymysql://root:{quote_plus(password)}@127.0.0.1:3306/{DB_NAME}?charset=utf8mb4"
)
q = lambda t: pd.read_sql(f"SELECT * FROM {t}", engine)

load_order = [
    ("category",   lambda: q("category").sort_values("product_category_name")),
    ("customer",   lambda: q("customer").sort_values("customer_unique_id")),
    ("seller",     lambda: q("seller").sort_values("seller_id")),
    ("product",    lambda: q("product").sort_values("product_id")),
    ("orders",     lambda: q("orders").sort_values("order_id")),
    ("order_item", lambda: q("order_item").sort_values(["order_id", "order_item_id"])),
    ("payment",    lambda: q("payment").sort_values(["order_id", "payment_sequential"])),
    ("review",     lambda: q("review").sort_values(["review_id", "order_id"])),
]

# table definitions copied from 01_create_schema.sql
schema = open("01_create_schema.sql", encoding="utf-8").read()
tables_sql = schema[schema.index("-- 1. CATEGORY"):schema.index("-- Verification")]

# the view v_order_analysis disappears when the database is recreated, so add it back
view_sql = ""
try:
    queries = open("02_queries.sql", encoding="utf-8").read()
    s = queries.index("CREATE OR REPLACE VIEW")
    view_sql = queries[s:queries.index(";", s) + 1] + "\n"
except (FileNotFoundError, ValueError):
    print("NOTE: 02_queries.sql not found here, so the view is NOT included. "
          "Run the CREATE OR REPLACE VIEW block of 02_queries.sql after the script.")

counts = {}
with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(f"""-- =====================================================================
-- Olist E-Commerce Management System
-- Phase 3: create database, create tables and insert ALL data with INSERT INTO
-- =====================================================================

DROP DATABASE IF EXISTS {DB_NAME};
CREATE DATABASE {DB_NAME}
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE {DB_NAME};

""")
    f.write(tables_sql)
    f.write("-- ---------------------------------------------------------------------\n")
    f.write("-- INSERT INTO statements (parent tables first)\n")
    f.write("-- ---------------------------------------------------------------------\n\n")
    f.write("SET autocommit = 0;\n\n")
    for name, loader in load_order:
        df = loader()
        counts[name] = len(df)
        write_inserts(f, name, df)
        print(f"  {name:<12} {len(df):>7} rows written")
        del df
    f.write("SET autocommit = 1;\n\n")
    if view_sql:
        f.write("-- View used for the analysis in Phase 4\n" + view_sql + "\n")
    f.write("-- ---------------------------------------------------------------------\n")
    f.write("-- Verification: rows per table\n")
    f.write("-- ---------------------------------------------------------------------\n")
    f.write("\nUNION ALL\n".join(
        f"SELECT '{n}' AS table_name, COUNT(*) AS total_rows FROM {n}" for n, _ in load_order) + ";\n")

print(f"\nWritten {OUT_FILE}")