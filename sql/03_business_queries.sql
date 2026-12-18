-- =====================================================================
-- 03_business_queries.sql  |  20 business questions answered with SQL
-- Skills shown: JOIN, GROUP BY, WHERE, HAVING, subqueries, CTEs,
--               CASE, window functions (RANK, LAG, SUM OVER, ROW_NUMBER)
-- Requires MySQL 8.0+ (window functions and CTEs)
-- =====================================================================
USE sales_analysis;

-- ---------------------------------------------------------------------
-- SECTION A: HEADLINE NUMBERS
-- ---------------------------------------------------------------------

-- Q1. What are our total revenue, profit, margin, orders and average order value?
SELECT ROUND(SUM(sales), 2)                                  AS total_revenue,
       ROUND(SUM(profit), 2)                                 AS total_profit,
       ROUND(SUM(profit) / SUM(sales) * 100, 2)              AS profit_margin_pct,
       COUNT(DISTINCT order_id)                              AS total_orders,
       ROUND(SUM(sales) / COUNT(DISTINCT order_id), 2)       AS avg_order_value
FROM order_items;

-- Q2. How did revenue and profit change from year to year?   (JOIN + GROUP BY)
SELECT YEAR(o.order_date)               AS order_year,
       ROUND(SUM(oi.sales), 2)          AS revenue,
       ROUND(SUM(oi.profit), 2)         AS profit,
       COUNT(DISTINCT o.order_id)       AS orders
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY YEAR(o.order_date)
ORDER BY order_year;

-- ---------------------------------------------------------------------
-- SECTION B: PRODUCTS
-- ---------------------------------------------------------------------

-- Q3. Top 10 products by revenue                               (JOIN + GROUP BY + LIMIT)
SELECT p.product_name, p.category,
       SUM(oi.quantity)          AS units_sold,
       ROUND(SUM(oi.sales), 2)   AS revenue,
       ROUND(SUM(oi.profit), 2)  AS profit,
       ROUND(SUM(oi.profit) / SUM(oi.sales) * 100, 1) AS margin_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY revenue DESC
LIMIT 10;

-- Q4. Which products earn MORE revenue than the average product?   (subquery in HAVING)
SELECT p.product_name, ROUND(SUM(oi.sales), 2) AS revenue
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name
HAVING SUM(oi.sales) > (SELECT SUM(sales) / COUNT(DISTINCT product_id) FROM order_items)
ORDER BY revenue DESC;

-- Q5. Best-selling product inside EACH category                (CTE + RANK window function)
WITH product_revenue AS (
    SELECT p.category, p.product_name, SUM(oi.sales) AS revenue,
           RANK() OVER (PARTITION BY p.category ORDER BY SUM(oi.sales) DESC) AS rank_in_category
    FROM order_items oi
    JOIN products p ON p.product_id = oi.product_id
    GROUP BY p.category, p.product_name
)
SELECT category, product_name, ROUND(revenue, 2) AS revenue
FROM product_revenue
WHERE rank_in_category = 1;

-- Q6. Sub-categories that LOSE money when discount is above 20%   (WHERE + GROUP BY + HAVING)
SELECT p.category, p.sub_category,
       COUNT(*)                  AS order_lines,
       ROUND(SUM(oi.sales), 2)   AS revenue,
       ROUND(SUM(oi.profit), 2)  AS profit
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
WHERE oi.discount > 0.20
GROUP BY p.category, p.sub_category
HAVING SUM(oi.profit) < 0
ORDER BY profit;

-- ---------------------------------------------------------------------
-- SECTION C: TIME TRENDS
-- ---------------------------------------------------------------------

-- Q7. Monthly revenue and profit                                (DATE_FORMAT + GROUP BY)
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS year_month_label,
       ROUND(SUM(oi.sales), 2)            AS revenue,
       ROUND(SUM(oi.profit), 2)           AS profit,
       COUNT(DISTINCT o.order_id)         AS orders
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY year_month_label;

-- Q8. Month-over-month revenue growth %                         (CTE + LAG window function)
WITH monthly AS (
    SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS ym, SUM(oi.sales) AS revenue
    FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
)
SELECT ym, ROUND(revenue, 2) AS revenue,
       ROUND((revenue - LAG(revenue) OVER (ORDER BY ym)) / LAG(revenue) OVER (ORDER BY ym) * 100, 1) AS mom_growth_pct
FROM monthly
ORDER BY ym;

-- Q9. Cumulative (running) revenue through the period           (SUM OVER)
WITH monthly AS (
    SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS ym, SUM(oi.sales) AS revenue
    FROM orders o JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
)
SELECT ym, ROUND(revenue, 2) AS revenue,
       ROUND(SUM(revenue) OVER (ORDER BY ym), 2) AS running_total
FROM monthly
ORDER BY ym;

-- Q10. What share of revenue comes from the holiday months (Nov-Dec)?   (WHERE + subquery)
SELECT ROUND(SUM(oi.sales), 2) AS holiday_revenue,
       ROUND(SUM(oi.sales) / (SELECT SUM(sales) FROM order_items) * 100, 1) AS pct_of_total_revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE MONTH(o.order_date) IN (11, 12);

-- ---------------------------------------------------------------------
-- SECTION D: CATEGORIES AND REGIONS
-- ---------------------------------------------------------------------

-- Q11. Category performance with share of total revenue          (JOIN + scalar subquery)
SELECT p.category,
       ROUND(SUM(oi.sales), 2)   AS revenue,
       ROUND(SUM(oi.profit), 2)  AS profit,
       ROUND(SUM(oi.profit) / SUM(oi.sales) * 100, 1) AS margin_pct,
       ROUND(SUM(oi.sales) / (SELECT SUM(sales) FROM order_items) * 100, 1) AS revenue_share_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category
ORDER BY revenue DESC;

-- Q12. Regional performance (exclude customers with unknown region)   (3-table JOIN + WHERE)
SELECT c.region,
       COUNT(DISTINCT o.order_id)  AS orders,
       COUNT(DISTINCT c.customer_id) AS customers,
       ROUND(SUM(oi.sales), 2)     AS revenue,
       ROUND(SUM(oi.profit), 2)    AS profit,
       ROUND(SUM(oi.profit) / SUM(oi.sales) * 100, 1) AS margin_pct,
       ROUND(AVG(oi.discount) * 100, 1) AS avg_discount_pct
FROM customers c
JOIN orders o       ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id   = o.order_id
WHERE c.region <> 'Unknown'
GROUP BY c.region
ORDER BY revenue DESC;

-- Q13. Profit matrix: region x category                          (conditional aggregation with CASE)
SELECT c.region,
       ROUND(SUM(CASE WHEN p.category = 'Technology'      THEN oi.profit ELSE 0 END), 2) AS technology_profit,
       ROUND(SUM(CASE WHEN p.category = 'Furniture'       THEN oi.profit ELSE 0 END), 2) AS furniture_profit,
       ROUND(SUM(CASE WHEN p.category = 'Office Supplies' THEN oi.profit ELSE 0 END), 2) AS office_supplies_profit
FROM order_items oi
JOIN orders o    ON o.order_id    = oi.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN products p  ON p.product_id  = oi.product_id
WHERE c.region <> 'Unknown'
GROUP BY c.region
ORDER BY c.region;

-- Q14. Does a bigger discount hurt margin?                       (CASE to build discount bands)
SELECT CASE WHEN discount = 0     THEN '1. No discount'
            WHEN discount <= 0.10 THEN '2. 1-10%'
            WHEN discount <= 0.20 THEN '3. 11-20%'
            ELSE                       '4. 21-30%' END AS discount_band,
       COUNT(*)                 AS order_lines,
       ROUND(SUM(sales), 2)     AS revenue,
       ROUND(SUM(profit), 2)    AS profit,
       ROUND(SUM(profit) / SUM(sales) * 100, 1) AS margin_pct
FROM order_items
GROUP BY discount_band
ORDER BY discount_band;

-- ---------------------------------------------------------------------
-- SECTION E: CUSTOMERS
-- ---------------------------------------------------------------------

-- Q15. Top 10 customers by lifetime revenue                      (JOIN + GROUP BY)
SELECT c.customer_id, c.customer_name, c.segment, c.region,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(oi.sales), 2)    AS lifetime_revenue
FROM customers c
JOIN orders o       ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id   = o.order_id
GROUP BY c.customer_id, c.customer_name, c.segment, c.region
ORDER BY lifetime_revenue DESC
LIMIT 10;

-- Q16. Customers spending ABOVE the average customer             (subquery in FROM + HAVING)
SELECT o.customer_id, ROUND(SUM(oi.sales), 2) AS total_spent
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY o.customer_id
HAVING SUM(oi.sales) > (
        SELECT AVG(customer_total)
        FROM (SELECT SUM(oi2.sales) AS customer_total
              FROM orders o2 JOIN order_items oi2 ON oi2.order_id = o2.order_id
              GROUP BY o2.customer_id) AS t)
ORDER BY total_spent DESC
LIMIT 15;

-- Q17. Customers who bought in 2024 but NOT in 2025 (churn risk)  (NOT EXISTS correlated subquery)
SELECT c.customer_id, c.customer_name, c.region, c.segment
FROM customers c
WHERE EXISTS (SELECT 1 FROM orders o
              WHERE o.customer_id = c.customer_id AND YEAR(o.order_date) = 2024)
  AND NOT EXISTS (SELECT 1 FROM orders o
                  WHERE o.customer_id = c.customer_id AND YEAR(o.order_date) = 2025)
ORDER BY c.customer_name;

-- Q18. Repeat vs one-time customers: how many orders does each customer place?   (subquery in FROM)
SELECT order_count_band, COUNT(*) AS customers
FROM (SELECT customer_id,
             CASE WHEN COUNT(*) = 1 THEN '1 order'
                  WHEN COUNT(*) BETWEEN 2 AND 5 THEN '2-5 orders'
                  WHEN COUNT(*) BETWEEN 6 AND 10 THEN '6-10 orders'
                  ELSE '11+ orders' END AS order_count_band
      FROM orders GROUP BY customer_id) AS bands
GROUP BY order_count_band
ORDER BY MIN(CASE order_count_band WHEN '1 order' THEN 1 WHEN '2-5 orders' THEN 2 WHEN '6-10 orders' THEN 3 ELSE 4 END);

-- Q19. Top 3 customers in each region                            (ROW_NUMBER + CTE)
WITH customer_revenue AS (
    SELECT c.region, c.customer_id, c.customer_name, SUM(oi.sales) AS revenue,
           ROW_NUMBER() OVER (PARTITION BY c.region ORDER BY SUM(oi.sales) DESC) AS rn
    FROM customers c
    JOIN orders o       ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id   = o.order_id
    WHERE c.region <> 'Unknown'
    GROUP BY c.region, c.customer_id, c.customer_name
)
SELECT region, customer_name, ROUND(revenue, 2) AS revenue, rn AS rank_in_region
FROM customer_revenue
WHERE rn <= 3
ORDER BY region, rn;

-- Q20. Segment performance: revenue per customer                 (JOIN + GROUP BY + WHERE)
SELECT c.segment,
       COUNT(DISTINCT c.customer_id) AS customers,
       ROUND(SUM(oi.sales), 2)       AS revenue,
       ROUND(SUM(oi.sales) / COUNT(DISTINCT c.customer_id), 2) AS revenue_per_customer,
       ROUND(SUM(oi.profit) / SUM(oi.sales) * 100, 1)           AS margin_pct
FROM customers c
JOIN orders o       ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id   = o.order_id
WHERE c.segment <> 'Unknown'
GROUP BY c.segment
ORDER BY revenue DESC;
