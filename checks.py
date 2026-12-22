import pandas as pd

customers = pd.read_csv("data/olist_customers_dataset.csv")
orders = pd.read_csv("data/olist_orders_dataset.csv")
reviews = pd.read_csv("data/olist_order_reviews_dataset.csv")
products = pd.read_csv("data/olist_products_dataset.csv")
translation = pd.read_csv("data/product_category_name_translation.csv")

print("customer_id unique:", customers.customer_id.nunique())
print("customer_unique_id unique:", customers.customer_unique_id.nunique())
print("review_id unique:", reviews.review_id.nunique(), "of", len(reviews))
print("orders with no review:", (~orders.order_id.isin(reviews.order_id)).sum())
print(orders.order_status.value_counts())
print(orders[orders.order_delivered_customer_date.isna()].order_status.value_counts())

missing = set(products.product_category_name.dropna()) - set(translation.product_category_name)
print("categories without translation:", missing)
