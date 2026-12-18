-- QuickDeal Order Manager - seed data (assessment Section 2, synthetic data, amounts in INR)
-- Seed orders are loaded directly with their statuses. The stock below is the CURRENT stock and is
-- not recalculated for seed orders that are already Shipped.

BEGIN;

INSERT INTO categories (category_id, category_name) VALUES
    (1, 'Computers'),
    (2, 'Accessories'),
    (3, 'Displays');

INSERT INTO customers (customer_id, name, industry, city, email) VALUES
    (1, 'Apex Solutions',    'IT Services', 'Chennai',    'accounts@apex.example'),
    (2, 'BrightEdge Retail', 'Retail',      'Bengaluru',  'accounts@brightedge.example'),
    (3, 'Nova Healthcare',   'Healthcare',  'Coimbatore', 'accounts@novahealth.example'),
    (4, 'Orion Education',   'Education',   'Hyderabad',  'accounts@orion-edu.example');

INSERT INTO products (product_id, product_code, name, category_id, unit_price, stock_qty) VALUES
    (1, 'P001', 'Laptop Pro 14',       1, 65000, 40),
    (2, 'P002', 'Wireless Mouse',      2,   800, 200),
    (3, 'P003', 'Mechanical Keyboard', 2,  3500, 120),
    (4, 'P004', 'Monitor 27 inch',     3, 18000, 60),
    (5, 'P005', 'USB-C Dock',          2,  7500, 80),
    (6, 'P006', 'HD Webcam',           2,  2500, 90);

INSERT INTO orders (order_id, customer_id, order_date, status, discount_percent, cancel_reason) VALUES
    (1001, 1, '2026-11-03', 'Shipped',    5,  NULL),
    (1002, 2, '2026-11-05', 'Submitted',  0,  NULL),
    (1003, 3, '2026-11-10', 'Shipped',   10,  NULL),
    (1004, 1, '2026-11-12', 'Cancelled',  0,  'Customer postponed purchase'),
    (1005, 4, '2026-11-15', 'Submitted',  5,  NULL),
    (1006, 2, '2026-11-18', 'Shipped',   15,  NULL);

-- Item order matters for shipping: items are processed in item_id order.
INSERT INTO order_items (item_id, order_id, product_id, quantity, unit_price) VALUES
    ( 1, 1001, 1,  2, 65000),
    ( 2, 1001, 2,  5,   800),
    ( 3, 1002, 3, 10,  3500),
    ( 4, 1002, 2, 10,   800),
    ( 5, 1003, 4,  5, 18000),
    ( 6, 1003, 5,  5,  7500),
    ( 7, 1004, 6, 20,  2500),
    ( 8, 1005, 1,  1, 65000),
    ( 9, 1005, 5,  2,  7500),
    (10, 1006, 4,  2, 18000),
    (11, 1006, 3,  4,  3500);

-- Users are created LOCKED: '!' is not a valid PBKDF2 hash, so nobody can log in until a password
-- is set with:  python main.py --set-password <username>   (see README). No passwords live in Git.
INSERT INTO users (user_id, username, password_hash, role) VALUES
    (1, 'meera',   '!', 'CLERK'),
    (2, 'karthik', '!', 'MANAGER');

COMMIT;
