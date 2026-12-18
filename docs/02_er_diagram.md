# 2. ER Diagram

```mermaid
erDiagram
    CUSTOMERS  ||--o{ ORDERS      : places
    ORDERS     ||--|{ ORDER_ITEMS : contains
    PRODUCTS   ||--o{ ORDER_ITEMS : "appears in"
    CATEGORIES ||--o{ PRODUCTS    : groups

    CUSTOMERS {
        INTEGER customer_id PK
        TEXT name "NOT NULL"
        TEXT industry
        TEXT city
        TEXT email "UNIQUE NOT NULL"
        TEXT created_at "DEFAULT CURRENT_TIMESTAMP"
    }
    CATEGORIES {
        INTEGER category_id PK
        TEXT category_name "UNIQUE NOT NULL"
    }
    PRODUCTS {
        INTEGER product_id PK
        TEXT product_code "UNIQUE NOT NULL"
        TEXT name "NOT NULL"
        INTEGER category_id FK
        REAL unit_price "CHECK > 0"
        INTEGER stock_qty "CHECK >= 0 DEFAULT 0"
    }
    ORDERS {
        INTEGER order_id PK "starts at 1001"
        INTEGER customer_id FK "NOT NULL"
        TEXT order_date "NOT NULL"
        TEXT status "CHECK in 5 statuses DEFAULT Draft"
        REAL discount_percent "CHECK 0-30 DEFAULT 0"
        TEXT cancel_reason
    }
    ORDER_ITEMS {
        INTEGER item_id PK
        INTEGER order_id FK "NOT NULL"
        INTEGER product_id FK "NOT NULL"
        INTEGER quantity "CHECK > 0"
        REAL unit_price "NOT NULL"
    }
    USERS {
        INTEGER user_id PK
        TEXT username "UNIQUE NOT NULL"
        TEXT password_hash "NOT NULL"
        TEXT role "CHECK CLERK or MANAGER"
    }
```

Plain-text version:

```
CATEGORIES 1 ──< PRODUCTS 1 ──< ORDER_ITEMS >── 1 ORDERS >── 1 CUSTOMERS
 (1 to many)       (1 to many)                (many to 1)    (many to 1)

USERS (stand-alone: authentication and role)
```

| Relationship | Cardinality | Enforced by |
|---|---|---|
| customers to orders | 1 to many (a customer may have 0..n orders; an order has exactly 1 customer) | orders.customer_id FK NOT NULL |
| orders to order_items | 1 to many (an order has 1..n items, R1) | order_items.order_id FK NOT NULL |
| products to order_items | 1 to many | order_items.product_id FK NOT NULL |
| categories to products | 1 to many | products.category_id FK |
| orders to products | many to many, through order_items | UNIQUE (order_id, product_id) |

order_items.unit_price is a deliberate copy of the price at the time of ordering, so a later price change does not alter past orders.
