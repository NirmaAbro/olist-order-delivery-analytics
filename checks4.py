import pandas as pd

files = {
    "customers": "olist_customers_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "translation": "product_category_name_translation.csv",
}

for name, f in files.items():
    df = pd.read_csv(f"data/{f}")
    print("\n==", name, "==")
    for col in df.columns:
        if df[col].dtype == "object":
            print(f"{col}: text, max length = {df[col].dropna().astype(str).str.len().max()}")
        else:
            print(f"{col}: number, min = {df[col].min()}, max = {df[col].max()}")