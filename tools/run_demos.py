"""Evidence for B2 (constraint tests), B4 (OOP shell samples), B6 (transactions/errors) and B8 (security).

Each section runs on a fresh in-memory seeded database. Log lines go to the log file given (default
docs/evidence/demo_app.log) in the same format as app.log.
Usage (from the project folder):  python -m tools.run_demos
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

from main import configure_logging
from models import (BulkOrderDiscount, Customer, DuplicateRecordError, Order, OrderStateError, Product,
                    RecordInUseError, StandardDiscount, User)
from repository import BASE_DIR, connect, create_schema
from service import QuickDealService

MEERA = User(1, "meera", "CLERK")
KARTHIK = User(2, "karthik", "MANAGER")


def fresh() -> QuickDealService:
    conn = connect(":memory:")
    create_schema(conn)
    return QuickDealService(conn)


def show(label: str, func) -> None:
    """Print a label and either the result or 'ExceptionName: message'."""
    try:
        result = func()
        print(f"  {label}\n    -> {result}")
    except Exception as exc:  # demo output: show exactly what was raised
        print(f"  {label}\n    -> {type(exc).__name__}: {exc}")


def b2_constraints() -> None:
    print("\n=== B2 Constraint tests")
    conn = fresh().conn
    tests = [
        ("1 Insert a product with unit_price = -5",
         "INSERT INTO products (product_code, name, category_id, unit_price, stock_qty) VALUES (?, ?, ?, ?, ?)",
         ("P900", "Test Product", 2, -5, 1)),
        ("2 Insert a second product with code P001",
         "INSERT INTO products (product_code, name, category_id, unit_price, stock_qty) VALUES (?, ?, ?, ?, ?)",
         ("P001", "Duplicate Laptop", 1, 65000, 1)),
        ("3 Insert an order for customer_id = 99",
         "INSERT INTO orders (customer_id, order_date) VALUES (?, ?)", (99, "2026-12-01")),
        ("4 Insert an order with discount_percent = 35",
         "INSERT INTO orders (customer_id, order_date, discount_percent) VALUES (?, ?, ?)", (1, "2026-12-01", 35)),
        ("5 Insert a second item for the same order and product",
         "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
         (1001, 1, 1, 65000)),
    ]
    for label, sql, params in tests:
        show(label, lambda s=sql, p=params: conn.execute(s, p).rowcount)


def b4_oop() -> None:
    print("\n=== B4 Object-oriented design (Python shell samples)")
    apex = Customer("Apex Solutions", "accounts@apex.example", "IT Services", "Chennai", 1)
    laptop = Product("P001", "Laptop Pro 14", 65000, 40, "Computers", 1)
    mouse = Product("P002", "Wireless Mouse", 800, 200, "Accessories", 2)
    o = Order(apex, StandardDiscount(5))
    o.add_item(laptop, 2)
    o.add_item(mouse, 5)
    show("o.gross(), o.net(), o.priority()", lambda: f"{o.gross()}, {o.net()}, {o.priority()}")
    show("o.add_item(mouse, 1)", lambda: o.add_item(mouse, 1))
    show("StandardDiscount(35)", lambda: StandardDiscount(35))
    show("BulkOrderDiscount().net_amount(50000, 20)", lambda: BulkOrderDiscount().net_amount(50000, 20))
    show("BulkOrderDiscount().net_amount(50000, 19)", lambda: BulkOrderDiscount().net_amount(50000, 19))
    show("[p.net_amount(100000, 25) for p in [StandardDiscount(10), BulkOrderDiscount(5)]]",
         lambda: " and ".join(str(p.net_amount(100000, 25)) for p in [StandardDiscount(10), BulkOrderDiscount(5)]))
    show("laptop.reduce_stock(50) when stock is 40", lambda: laptop.reduce_stock(50))
    show("str(o)", lambda: str(o))


def b6_transactions() -> None:
    print("\n=== B6 Transactions, error handling and logging")
    svc = fresh()
    stock = lambda code: svc.find_product(code).stock  # noqa: E731

    # 1 - S9: ship order 1008 (P003 x 3 then P001 x 50) after S7 has shipped 1002
    svc.ship_order(1002)
    svc.place_order(MEERA, 2, {"P003": 3, "P002": 4}, 5)          # 1007 (S4)
    svc.place_order(MEERA, 1, {"P003": 3, "P001": 50}, 0)         # 1008 (S8)
    print(f"  1 Before S9: P003 = {stock('P003')}, P001 = {stock('P001')}")
    show("1 Ship order 1008", lambda: svc.ship_order(1008))
    print(f"    After rollback: P003 = {stock('P003')}, P001 = {stock('P001')}, "
          f"order 1008 status = {svc.get_order(1008).status}")

    # 2 - price rise inside a transaction, then ROLLBACK
    conn = fresh().conn
    sql = ("SELECT p.name, printf('%.2f', p.unit_price) FROM products p JOIN categories c "
           "ON c.category_id = p.category_id WHERE c.category_name = ? ORDER BY p.product_id")
    conn.execute("BEGIN")
    conn.execute("UPDATE products SET unit_price = unit_price * 1.10 WHERE category_id = "
                 "(SELECT category_id FROM categories WHERE category_name = ?)", ("Accessories",))
    inside = ", ".join(f"{n} {p}" for n, p in conn.execute(sql, ("Accessories",)))
    conn.execute("ROLLBACK")
    after = ", ".join(f"{n} {p}" for n, p in conn.execute(sql, ("Accessories",)))
    print(f"  2 Inside the transaction: {inside}")
    print(f"    After ROLLBACK:         {after}")

    # 3 - delete a customer who has orders
    svc3 = fresh()
    show("3 Delete customer 1 (Apex Solutions)", lambda: svc3.delete_customer(1))
    print(f"    Customer 1 still present: {svc3.get_customer(1) is not None}")

    # 4 - duplicate email
    show("4 Add customer Apex Trading with email accounts@apex.example",
         lambda: svc3.add_customer("Apex Trading", "accounts@apex.example", "IT Services", "Chennai"))
    print(f"    Customers in table: {svc3.conn.execute('SELECT COUNT(*) FROM customers').fetchone()[0]}")

    # 5 - ship 1002 a second time
    show("5 Ship order 1002 a second time", lambda: svc.ship_order(1002))


def b8_security() -> None:
    print("\n=== B8 Database and application security")
    svc = fresh()
    found = svc.search_customers("' OR '1'='1")
    print(f"  Search customer text: ' OR '1'='1\n    -> {'No customers found.' if not found else found}")

    demo_password = "same-password-for-both"  # demo only, in-memory database
    svc.set_password("meera", demo_password)
    svc.set_password("karthik", demo_password)
    print("  users table after setting the SAME password for both users:")
    for user_id, username, password_hash, role in svc.conn.execute(
            "SELECT user_id, username, password_hash, role FROM users ORDER BY user_id"):
        print(f"    {user_id} | {username} | {role} | {password_hash[:60]}... ({len(password_hash)} chars)")

    show("Clerk (meera) gives a 20 percent discount", lambda: svc.place_order(MEERA, 1, {"P001": 1}, 20))
    show("Karthik (MANAGER) gives a 20 percent discount for customer 1",
         lambda: str(svc.place_order(KARTHIK, 1, {"P001": 1}, 20)))


def main() -> None:
    log_path = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE_DIR / "docs" / "evidence" / "demo_app.log"
    log_path.unlink(missing_ok=True)
    configure_logging(log_path)
    b2_constraints()
    b4_oop()
    b6_transactions()
    b8_security()
    print(f"\nLog lines written to {log_path.relative_to(BASE_DIR) if log_path.is_relative_to(BASE_DIR) else log_path}")


if __name__ == "__main__":
    main()
