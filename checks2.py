import pandas as pd

orders = pd.read_csv("data/olist_orders_dataset.csv")
items = pd.read_csv("data/olist_order_items_dataset.csv")
payments = pd.read_csv("data/olist_order_payments_dataset.csv")

print("orders with no items:", (~orders.order_id.isin(items.order_id)).sum())
print("orders with no payments:", (~orders.order_id.isin(payments.order_id)).sum())
print("items whose order is missing:", (~items.order_id.isin(orders.order_id)).sum())