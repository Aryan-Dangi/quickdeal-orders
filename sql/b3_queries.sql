-- QuickDeal B3: SQL queries, joins, aggregates, views and indexes
-- Run against a freshly seeded database:  python -m tools.b3_run_queries
-- Net amount for an order = sum of line totals x (1 - discount / 100). Amounts shown with 2 decimals.
-- Because the discount is per order, summing line_total x (1 - discount/100) per customer gives the same
-- result as summing each order's net.

-- Q1. Non-cancelled orders with customer name, status and net amount, highest net first (JOIN, WHERE, ORDER BY)
SELECT o.order_id,
       c.name AS customer,
       o.status,
       printf('%.2f', SUM(i.quantity * i.unit_price) * (1 - o.discount_percent / 100.0)) AS net_amount
FROM orders o
JOIN customers c   ON c.customer_id = o.customer_id
JOIN order_items i ON i.order_id = o.order_id
WHERE o.status <> 'Cancelled'
GROUP BY o.order_id, c.name, o.status
ORDER BY SUM(i.quantity * i.unit_price) * (1 - o.discount_percent / 100.0) DESC;

-- Q2. Industries of customers with at least one non-cancelled order, alphabetical (DISTINCT)
SELECT DISTINCT c.industry
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status <> 'Cancelled'
ORDER BY c.industry;

-- Q3. Customers with number of non-cancelled orders and total net, only total net above 80,000 (GROUP BY, HAVING)
SELECT c.name AS customer,
       COUNT(DISTINCT o.order_id) AS orders,
       printf('%.2f', SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0))) AS total_net
FROM customers c
JOIN orders o      ON o.customer_id = c.customer_id
JOIN order_items i ON i.order_id = o.order_id
WHERE o.status <> 'Cancelled'
GROUP BY c.customer_id, c.name
HAVING SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0)) > 80000
ORDER BY SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0)) DESC;

-- Q4. Top 3 products by total quantity in non-cancelled orders; ties by product name A-Z (JOIN, SUM, ORDER BY, LIMIT)
SELECT p.name AS product,
       SUM(i.quantity) AS total_qty
FROM order_items i
JOIN orders o   ON o.order_id = i.order_id
JOIN products p ON p.product_id = i.product_id
WHERE o.status <> 'Cancelled'
GROUP BY p.product_id, p.name
ORDER BY total_qty DESC, p.name ASC
LIMIT 3;

-- Q5. Products never sold in a non-cancelled order (subquery)
SELECT p.product_code, p.name
FROM products p
WHERE p.product_id NOT IN (SELECT i.product_id
                           FROM order_items i
                           JOIN orders o ON o.order_id = i.order_id
                           WHERE o.status <> 'Cancelled');

-- Q6. Category summary: product count, average, minimum and maximum price, total stock (COUNT, AVG, MIN, MAX, SUM)
SELECT cat.category_name AS category,
       COUNT(*) AS products,
       printf('%.2f', AVG(p.unit_price)) AS avg_price,
       printf('%.2f', MIN(p.unit_price)) AS min_price,
       printf('%.2f', MAX(p.unit_price)) AS max_price,
       SUM(p.stock_qty) AS total_stock
FROM products p
JOIN categories cat ON cat.category_id = p.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY cat.category_name;

-- Q7. Every customer with order count incl. cancelled, after inserting Zenith Logistics; then delete it (LEFT JOIN, INSERT, DELETE)
INSERT INTO customers (name, industry, city, email)
VALUES ('Zenith Logistics', 'Logistics', 'Coimbatore', 'accounts@zenith.example');

SELECT c.name AS customer,
       COUNT(o.order_id) AS order_count
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
ORDER BY c.name;

DELETE FROM customers WHERE email = 'accounts@zenith.example';

-- Q8. View and index
CREATE VIEW v_order_summary AS
SELECT o.order_id,
       c.name AS customer_name,
       o.status,
       printf('%.2f', g.gross) AS gross_amount,
       o.discount_percent,
       printf('%.2f', g.gross * (1 - o.discount_percent / 100.0)) AS net_amount,
       CASE WHEN ROUND(g.gross * (1 - o.discount_percent / 100.0), 2) >= 100000
            THEN 'High Value' ELSE 'Standard' END AS priority
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN (SELECT order_id, SUM(quantity * unit_price) AS gross
      FROM order_items
      GROUP BY order_id) g ON g.order_id = o.order_id;

SELECT * FROM v_order_summary WHERE priority = 'High Value';

-- Query plan for Q3 BEFORE the index (statistics refreshed with ANALYZE so the planner sees real row counts)
ANALYZE;
EXPLAIN QUERY PLAN
SELECT c.name AS customer, COUNT(DISTINCT o.order_id) AS orders,
       printf('%.2f', SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0))) AS total_net
FROM customers c
JOIN orders o      ON o.customer_id = c.customer_id
JOIN order_items i ON i.order_id = o.order_id
WHERE o.status <> 'Cancelled'
GROUP BY c.customer_id, c.name
HAVING SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0)) > 80000
ORDER BY SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0)) DESC;

CREATE INDEX idx_orders_customer ON orders (customer_id);

-- Query plan for Q3 AFTER the index
ANALYZE;
EXPLAIN QUERY PLAN
SELECT c.name AS customer, COUNT(DISTINCT o.order_id) AS orders,
       printf('%.2f', SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0))) AS total_net
FROM customers c
JOIN orders o      ON o.customer_id = c.customer_id
JOIN order_items i ON i.order_id = o.order_id
WHERE o.status <> 'Cancelled'
GROUP BY c.customer_id, c.name
HAVING SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0)) > 80000
ORDER BY SUM(i.quantity * i.unit_price * (1 - o.discount_percent / 100.0)) DESC;
