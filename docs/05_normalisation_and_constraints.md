# 5. Database Design, Normalisation and Constraints

## DBMS vs RDBMS and keys
- A **DBMS** stores and retrieves data. An **RDBMS** (SQLite, MySQL, PostgreSQL) stores it in related tables and enforces keys and constraints between them.
- **Primary key**: uniquely identifies a row (order_id). **Foreign key**: points to a primary key in another table (orders.customer_id). **Candidate / unique key**: another unique column (product_code, email). **Composite key**: (order_id, product_id) in order_items.

## Step 0: flat sheet (unnormalised)
| order | date | customer | city | items (product:qty) | product names | category | price | disc |
|---|---|---|---|---|---|---|---|---|
| 1001 | 2026-11-03 | Apex Solutions | Chennai | P001:2, P002:5 | Laptop Pro 14, Wireless Mouse | Computers, Accessories | 65000, 800 | 5 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | P003:10, P002:10 | Mechanical Keyboard, Wireless Mouse | Accessories, Accessories | 3500, 800 | 0 |

Problems: cells hold lists (repeating groups), product details repeat in every order, and changing a product's price or a customer's city means editing many rows (update anomalies).

## Step 1: 1NF (one row per order line, single value in every cell)
Problem removed: cells hold several values (repeating item groups).

| order_id | order_date | customer | customer_city | product_code | product_name | category | unit_price | qty | discount |
|---|---|---|---|---|---|---|---|---|---|
| 1001 | 2026-11-03 | Apex Solutions | Chennai | P001 | Laptop Pro 14 | Computers | 65000 | 2 | 5 |
| 1001 | 2026-11-03 | Apex Solutions | Chennai | P002 | Wireless Mouse | Accessories | 800 | 5 | 5 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | P003 | Mechanical Keyboard | Accessories | 3500 | 10 | 0 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | P002 | Wireless Mouse | Accessories | 800 | 10 | 0 |

Key = (order_id, product_code).

## Step 2: 2NF (remove partial dependencies on part of the composite key)
Problem removed: order and customer details depend only on order_id, and product details depend only on product_code.

- **orders** (order_id PK, order_date, customer, customer_city, discount)
- **products** (product_code PK, product_name, category, unit_price)
- **order_items** (order_id, product_code, qty): key = order_id + product

| orders | | | | |
|---|---|---|---|---|
| order_id | order_date | customer | customer_city | discount |
| 1001 | 2026-11-03 | Apex Solutions | Chennai | 5 |
| 1002 | 2026-11-05 | BrightEdge Retail | Bengaluru | 0 |

| products | | | |
|---|---|---|---|
| product_code | product_name | category | unit_price |
| P001 | Laptop Pro 14 | Computers | 65000 |
| P002 | Wireless Mouse | Accessories | 800 |
| P003 | Mechanical Keyboard | Accessories | 3500 |

| order_items | | |
|---|---|---|
| order_id | product_code | qty |
| 1001 | P001 | 2 |
| 1001 | P002 | 5 |
| 1002 | P003 | 10 |
| 1002 | P002 | 10 |

## Step 3: 3NF (remove transitive dependencies)
Problem removed: customer_city depends on the customer, not the order, and category depends on the product (and its name would repeat).

Final tables: **customers** (customer_id, name, industry, city, email), **categories** (category_id, category_name), **products** (product_id, product_code, name, category_id FK, unit_price, stock_qty), **orders** (order_id, customer_id FK, order_date, status, discount_percent, cancel_reason), **order_items** (item_id, order_id FK, product_id FK, quantity, unit_price, UNIQUE(order_id, product_id)), plus **users** for login.

Surrogate integer keys (customer_id, product_id, item_id) are used as primary keys. The natural keys (email, product_code, order_id + product_id) stay UNIQUE. order_items.unit_price records the price at the time of sale (a historical fact, not a dependency on products).

## Constraints in schema.sql
| Table | Columns and constraints |
|---|---|
| categories | category_id PK, category_name TEXT UNIQUE NOT NULL |
| customers | customer_id PK, name NOT NULL, industry, city, email UNIQUE NOT NULL, created_at DEFAULT CURRENT_TIMESTAMP |
| products | product_id PK, product_code UNIQUE NOT NULL, name NOT NULL, category_id FK to categories, unit_price CHECK > 0, stock_qty CHECK >= 0 DEFAULT 0 |
| orders | order_id PK (AUTOINCREMENT, first value 1001), customer_id FK NOT NULL, order_date NOT NULL, status CHECK in Draft/Submitted/Approved/Shipped/Cancelled DEFAULT Draft, discount_percent CHECK 0 to 30 DEFAULT 0, cancel_reason; extra CHECK: a Cancelled order must have a reason (R5) |
| order_items | item_id PK, order_id FK NOT NULL, product_id FK NOT NULL, quantity CHECK > 0, unit_price NOT NULL, UNIQUE (order_id, product_id) |
| users | user_id PK, username UNIQUE NOT NULL, password_hash NOT NULL, role CHECK in CLERK, MANAGER |

Foreign keys are switched on for every connection with `PRAGMA foreign_keys = ON` (repository.connect).

## Constraint tests (actual output)
Produced by `python -m tools.run_demos`; full output in [evidence/B2_B4_B6_B8_demo_output.txt](evidence/B2_B4_B6_B8_demo_output.txt).

| # | Sample input | Expected output | Actual output |
|---|---|---|---|
| 1 | Insert a product with unit_price = -5 | CHECK constraint failed | `IntegrityError: CHECK constraint failed: unit_price > 0` |
| 2 | Insert a second product with code P001 | UNIQUE constraint failed: products.product_code | `IntegrityError: UNIQUE constraint failed: products.product_code` |
| 3 | Insert an order for customer_id = 99 | FOREIGN KEY constraint failed | `IntegrityError: FOREIGN KEY constraint failed` |
| 4 | Insert an order with discount_percent = 35 | CHECK constraint failed | `IntegrityError: CHECK constraint failed: discount_percent BETWEEN 0 AND 30` |
| 5 | Insert a second item for the same order and product | UNIQUE constraint failed: order_items.order_id, order_items.product_id | `IntegrityError: UNIQUE constraint failed: order_items.order_id, order_items.product_id` |

SQLite 3.53 appends the failing CHECK expression to the message; the expected text is the start of each message. The same five checks are automated in `test_constraints`.

## SQL statement categories
| Statement | Category | Statement | Category | Statement | Category |
|---|---|---|---|---|---|
| CREATE TABLE | DDL | SELECT | DQL | COMMIT | TCL |
| INSERT | DML | GRANT | DCL | ROLLBACK | TCL |
| ALTER TABLE | DDL | UPDATE | DML | DROP TABLE | DDL |
| REVOKE | DCL | DELETE | DML | | |

DDL = Data Definition (structure), DML = Data Manipulation (rows), DQL = Data Query, DCL = Data Control (permissions), TCL = Transaction Control. SQLite has no users or permissions, so GRANT and REVOKE are theory here. In PostgreSQL / MySQL, for example: `GRANT SELECT, INSERT ON orders TO clerk_role;` and `REVOKE INSERT ON orders FROM clerk_role;`.
