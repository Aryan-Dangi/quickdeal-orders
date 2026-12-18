-- QuickDeal Order Manager - schema (SQLite, 3NF)
-- Final tables after normalisation: customers, categories, products, orders, order_items (+ users).
-- Foreign keys are enforced per connection: PRAGMA foreign_keys = ON.

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_order_summary;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS users;

CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY,
    category_name TEXT    NOT NULL UNIQUE
);

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL,
    industry    TEXT,
    city        TEXT,
    email       TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE products (
    product_id   INTEGER PRIMARY KEY,
    product_code TEXT    NOT NULL UNIQUE,
    name         TEXT    NOT NULL,
    category_id  INTEGER REFERENCES categories (category_id),
    unit_price   REAL    NOT NULL CHECK (unit_price > 0),
    stock_qty    INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0)
);

-- AUTOINCREMENT + the sqlite_sequence row below make the first order_id 1001.
CREATE TABLE orders (
    order_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id      INTEGER NOT NULL REFERENCES customers (customer_id),
    order_date       TEXT    NOT NULL,
    status           TEXT    NOT NULL DEFAULT 'Draft'
                     CHECK (status IN ('Draft', 'Submitted', 'Approved', 'Shipped', 'Cancelled')),
    discount_percent REAL    NOT NULL DEFAULT 0 CHECK (discount_percent BETWEEN 0 AND 30),
    cancel_reason    TEXT,
    -- R5: a cancellation always carries a reason
    CHECK (status <> 'Cancelled' OR TRIM(COALESCE(cancel_reason, '')) <> '')
);
INSERT INTO sqlite_sequence (name, seq) VALUES ('orders', 1000);

CREATE TABLE order_items (
    item_id    INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders (order_id),
    product_id INTEGER NOT NULL REFERENCES products (product_id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL    NOT NULL,
    UNIQUE (order_id, product_id)          -- R1: a product appears only once in an order
);

CREATE TABLE users (
    user_id       INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,           -- PBKDF2-SHA256, salted; never plain text
    role          TEXT NOT NULL CHECK (role IN ('CLERK', 'MANAGER'))
);
