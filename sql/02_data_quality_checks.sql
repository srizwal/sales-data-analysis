-- =====================================================================
-- 02_data_quality_checks.sql  |  Always validate data after loading it
-- =====================================================================
USE sales_analysis;

-- C1. Row counts: do they match the CSV files?
SELECT 'customers' AS table_name, COUNT(*) AS row_count FROM customers
UNION ALL SELECT 'products',    COUNT(*) FROM products
UNION ALL SELECT 'orders',      COUNT(*) FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items;

-- C2. Orphan check: order lines with no matching order (should return 0 rows)
SELECT oi.order_line_id
FROM order_items oi
LEFT JOIN orders o ON o.order_id = oi.order_id
WHERE o.order_id IS NULL;

-- C3. Customers that never placed an order (LEFT JOIN + IS NULL)
SELECT c.customer_id, c.customer_name
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL;

-- C4. Date range and basic sanity of the data
SELECT MIN(order_date) AS first_order, MAX(order_date) AS last_order,
       MIN(quantity) AS min_qty, MAX(discount) AS max_discount,
       SUM(sales < 0) AS negative_sales_rows
FROM order_items oi JOIN orders o ON o.order_id = oi.order_id;
