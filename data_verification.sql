USE olist_db;

-- 1. Empty order dates. Expected: 160 / 1783 / 2965
SELECT SUM(order_approved_at IS NULL)            AS no_approved,
       SUM(order_delivered_carrier_date IS NULL) AS no_carrier,
       SUM(order_delivered_customer_date IS NULL) AS no_delivered
FROM orders;

-- 2. Products with no category. Expected: 610
SELECT COUNT(*) AS products_no_category
FROM product WHERE product_category_name IS NULL;

-- 3. Reviews without comments. Expected: 87656 / 58247
SELECT SUM(review_comment_title IS NULL)   AS no_title,
       SUM(review_comment_message IS NULL) AS no_message
FROM review;

-- 4. Every order should join to its customer. Expected: 99441
SELECT COUNT(*) AS joined_orders
FROM orders o JOIN customer c ON c.customer_unique_id = o.customer_unique_id;

-- 5. Date range of the data
SELECT MIN(order_purchase_timestamp) AS first_order,
       MAX(order_purchase_timestamp) AS last_order
FROM orders;