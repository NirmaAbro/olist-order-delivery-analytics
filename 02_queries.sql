-- =====================================================================
-- Olist E-Commerce Management System
-- Phase 3: SQL queries and data analysis (MySQL 8.x)
-- Run ONE query at a time: click inside it and press Ctrl+Enter
-- =====================================================================
USE olist_db;

-- ---------------------------------------------------------------------
-- A. DATA QUALITY CHECKS IN SQL
-- ---------------------------------------------------------------------

-- Q1. Delivery date versus order status (finds inconsistencies)
SELECT order_status,
       SUM(order_delivered_customer_date IS NULL)     AS no_delivery_date,
       SUM(order_delivered_customer_date IS NOT NULL) AS has_delivery_date
FROM orders
GROUP BY order_status
ORDER BY order_status;

-- Q2. Which orders have no items? (LEFT JOIN + IS NULL)
SELECT o.order_status, COUNT(*) AS orders_without_items
FROM orders o
LEFT JOIN order_item oi ON oi.order_id = o.order_id
WHERE oi.order_id IS NULL
GROUP BY o.order_status
ORDER BY orders_without_items DESC;

-- Q3. Orders that have no review (subquery with NOT EXISTS)
SELECT COUNT(*) AS orders_without_review
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM review r WHERE r.order_id = o.order_id);

-- ---------------------------------------------------------------------
-- B. SIMPLE SELECTIONS AND AGGREGATIONS (COUNT, SUM, AVG)
-- ---------------------------------------------------------------------

-- Q4. Share of orders per status
SELECT order_status,
       COUNT(*) AS total_orders,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2) AS percentage
FROM orders
GROUP BY order_status
ORDER BY total_orders DESC;

-- Q5. Payment methods: number of payments, total value, average value
SELECT payment_type,
       COUNT(*)                     AS payments,
       ROUND(SUM(payment_value), 2) AS total_value,
       ROUND(AVG(payment_value), 2) AS avg_value
FROM payment
GROUP BY payment_type
ORDER BY total_value DESC;

-- Q6. Monthly revenue of delivered orders (JOIN + GROUP BY)
SELECT DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS month,
       COUNT(DISTINCT o.order_id)                       AS orders,
       ROUND(SUM(oi.price), 2)                          AS revenue
FROM orders o
JOIN order_item oi ON oi.order_id = o.order_id
WHERE o.order_status = 'delivered'
GROUP BY DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m')
ORDER BY month;

-- ---------------------------------------------------------------------
-- C. JOINS WITH GROUP BY AND HAVING
-- ---------------------------------------------------------------------

-- Q7. Top 10 product categories by revenue (4 tables joined)
-- Note: products without a category are excluded by the inner join
SELECT c.product_category_name_english AS category,
       COUNT(*)                        AS items_sold,
       ROUND(SUM(oi.price), 2)         AS revenue,
       ROUND(AVG(oi.price), 2)         AS avg_price
FROM order_item oi
JOIN product  p ON p.product_id = oi.product_id
JOIN category c ON c.product_category_name = p.product_category_name
GROUP BY c.product_category_name_english
ORDER BY revenue DESC
LIMIT 10;

-- Q8. Average delivery time per state (only states with at least 100 delivered orders)
SELECT delivery_state,
       COUNT(*) AS delivered_orders,
       ROUND(AVG(DATEDIFF(order_delivered_customer_date, order_purchase_timestamp)), 1) AS avg_delivery_days
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
GROUP BY delivery_state
HAVING COUNT(*) >= 100
ORDER BY avg_delivery_days DESC;

-- Q9. Do late deliveries get lower review scores?
SELECT CASE WHEN DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)
            THEN 'Late' ELSE 'On time' END AS delivery_status,
       COUNT(*)                            AS reviews,
       ROUND(AVG(r.review_score), 2)       AS avg_review_score
FROM orders o
JOIN review r ON r.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY CASE WHEN DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date)
              THEN 'Late' ELSE 'On time' END;

-- Q10. Best sellers: at least 100 items sold, ranked by revenue
SELECT s.seller_id, s.seller_state,
       COUNT(*)                AS items_sold,
       ROUND(SUM(oi.price), 2) AS revenue
FROM seller s
JOIN order_item oi ON oi.seller_id = s.seller_id
GROUP BY s.seller_id, s.seller_state
HAVING COUNT(*) >= 100
ORDER BY revenue DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- D. MULTI-CONDITION QUERIES AND SUBQUERIES
-- ---------------------------------------------------------------------

-- Q11. Delivered orders that arrived more than 10 days late in SP, RJ or MG
SELECT order_id, delivery_state,
       order_estimated_delivery_date,
       order_delivered_customer_date,
       DATEDIFF(order_delivered_customer_date, order_estimated_delivery_date) AS days_late
FROM orders
WHERE order_status = 'delivered'
  AND delivery_state IN ('SP', 'RJ', 'MG')
  AND DATEDIFF(order_delivered_customer_date, order_estimated_delivery_date) > 10
ORDER BY days_late DESC
LIMIT 20;

-- Q12. Orders paid more than the average order total (nested subquery)
SELECT order_id, ROUND(total_paid, 2) AS total_paid
FROM (SELECT order_id, SUM(payment_value) AS total_paid
      FROM payment
      GROUP BY order_id) AS order_totals
WHERE total_paid > (SELECT AVG(t.total)
                    FROM (SELECT SUM(payment_value) AS total
                          FROM payment
                          GROUP BY order_id) AS t)
ORDER BY total_paid DESC
LIMIT 10;

-- Q13. Repeat customers: how many people ordered more than once?
SELECT COUNT(*) AS repeat_customers
FROM (SELECT customer_unique_id
      FROM orders
      GROUP BY customer_unique_id
      HAVING COUNT(*) > 1) AS repeaters;

-- ---------------------------------------------------------------------
-- E. VIEW: one row per order, ready to export to Python (Phase 4)
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_order_analysis AS
SELECT o.order_id,
       o.customer_unique_id,
       o.order_status,
       o.delivery_state,
       o.order_purchase_timestamp,
       o.order_delivered_customer_date,
       o.order_estimated_delivery_date,
       DATEDIFF(o.order_delivered_customer_date, o.order_purchase_timestamp)       AS delivery_days,
       DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date)  AS delay_days,
       i.items_count,
       i.items_value,
       i.freight_total,
       p.payment_total,
       r.review_score
FROM orders o
LEFT JOIN (SELECT order_id, COUNT(*) AS items_count,
                  SUM(price) AS items_value, SUM(freight_value) AS freight_total
           FROM order_item GROUP BY order_id) AS i ON i.order_id = o.order_id
LEFT JOIN (SELECT order_id, SUM(payment_value) AS payment_total
           FROM payment GROUP BY order_id) AS p ON p.order_id = o.order_id
LEFT JOIN (SELECT order_id, AVG(review_score) AS review_score
           FROM review GROUP BY order_id) AS r ON r.order_id = o.order_id;

-- Q14. Use the view: average review score by delivery state
SELECT delivery_state,
       COUNT(*)                  AS orders,
       ROUND(AVG(review_score), 2) AS avg_review_score,
       ROUND(AVG(delay_days), 1)   AS avg_delay_days
FROM v_order_analysis
WHERE order_status = 'delivered'
GROUP BY delivery_state
HAVING COUNT(*) >= 100
ORDER BY avg_review_score;