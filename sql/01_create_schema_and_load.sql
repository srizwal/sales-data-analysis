-- =====================================================================
-- 01_create_schema_and_load.sql
-- Creates the sales_analysis database, 4 related tables and loads the
-- cleaned CSV files produced by src/01_clean_data.py
--
-- Run from the PROJECT ROOT folder so the relative CSV paths work:
--   mysql --local-infile=1 -u root -p < sql/01_create_schema_and_load.sql
-- =====================================================================
SET GLOBAL local_infile = 1;

DROP DATABASE IF EXISTS sales_analysis;
CREATE DATABASE sales_analysis CHARACTER SET utf8mb4;
USE sales_analysis;

-- ---------- Tables (star-schema style: 3 dimension tables + 1 fact table) ----------
CREATE TABLE customers (
    customer_id    VARCHAR(10)  PRIMARY KEY,
    customer_name  VARCHAR(60),
    segment        VARCHAR(20),
    region         VARCHAR(20),
    city           VARCHAR(40)
);

CREATE TABLE products (
    product_id     VARCHAR(10)  PRIMARY KEY,
    product_name   VARCHAR(80),
    category       VARCHAR(30),
    sub_category   VARCHAR(30),
    unit_cost      DECIMAL(10,2),
    unit_price     DECIMAL(10,2)
);

CREATE TABLE orders (
    order_id       VARCHAR(15)  PRIMARY KEY,
    order_date     DATE         NOT NULL,
    ship_mode      VARCHAR(20),
    customer_id    VARCHAR(10)  NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    INDEX idx_order_date (order_date)
);

CREATE TABLE order_items (
    order_line_id  INT          PRIMARY KEY,
    order_id       VARCHAR(15)  NOT NULL,
    product_id     VARCHAR(10)  NOT NULL,
    quantity       INT,
    discount       DECIMAL(4,2),
    sales          DECIMAL(12,2),
    profit         DECIMAL(12,2),
    FOREIGN KEY (order_id)   REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- ---------- Load the CSV files (parents first, then children) ----------
LOAD DATA LOCAL INFILE 'data/processed/customers.csv'
INTO TABLE customers FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/processed/products.csv'
INTO TABLE products FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/processed/orders.csv'
INTO TABLE orders FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/processed/order_items.csv'
INTO TABLE order_items FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n' IGNORE 1 LINES;

-- ---------- A reusable "one big table" view (handy for Power BI / quick checks) ----------
CREATE OR REPLACE VIEW v_sales_detail AS
SELECT oi.order_line_id, o.order_id, o.order_date, o.ship_mode,
       c.customer_id, c.customer_name, c.segment, c.region, c.city,
       p.product_id, p.product_name, p.category, p.sub_category,
       oi.quantity, oi.discount, oi.sales, oi.profit
FROM order_items oi
JOIN orders    o ON o.order_id    = oi.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = oi.product_id;
