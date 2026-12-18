"""Data-access tier: Repository interface plus SQLite implementations.

Every statement uses ? placeholders (parameterised); user input is never concatenated into SQL.
Repositories do not commit: the service layer owns transactions (BEGIN / COMMIT / ROLLBACK).
"""
from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path

from models import Customer, Order, OrderItem, Product, StandardDiscount, User

BASE_DIR = Path(__file__).resolve().parent
SCHEMA_FILE = BASE_DIR / "schema.sql"
SEED_FILE = BASE_DIR / "seed.sql"


# --------------------------------------------------------------------------- connection helpers
def connect(db_path: str | Path = ":memory:") -> sqlite3.Connection:
    """Open a connection in autocommit mode so transactions are explicit (TCL), with FKs enforced."""
    conn = sqlite3.connect(str(db_path), isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn: sqlite3.Connection, seed: bool = True) -> None:
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    if seed:
        conn.executescript(SEED_FILE.read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = ON")


@contextmanager
def transaction(conn: sqlite3.Connection, immediate: bool = False):
    """BEGIN ... COMMIT, or ROLLBACK if anything inside raises (atomicity)."""
    conn.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


# --------------------------------------------------------------------------- interface
class Repository(ABC):
    """Interface every repository implements (CRUD)."""

    @abstractmethod
    def add(self, entity) -> int: ...

    @abstractmethod
    def get(self, key): ...

    @abstractmethod
    def update(self, entity) -> None: ...

    @abstractmethod
    def delete(self, key) -> int: ...


class SqliteRepository(Repository, ABC):
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn


# --------------------------------------------------------------------------- customers
class SqliteCustomerRepository(SqliteRepository):
    @staticmethod
    def _to_customer(row: sqlite3.Row) -> Customer:
        return Customer(row["name"], row["email"], row["industry"], row["city"], row["customer_id"])

    def add(self, customer: Customer) -> int:
        cur = self.conn.execute(
            "INSERT INTO customers (name, industry, city, email) VALUES (?, ?, ?, ?)",
            (customer.name, customer.industry, customer.city, customer.email))
        customer.customer_id = cur.lastrowid
        return cur.lastrowid

    def get(self, customer_id: int) -> Customer | None:
        row = self.conn.execute("SELECT * FROM customers WHERE customer_id = ?", (customer_id,)).fetchone()
        return self._to_customer(row) if row else None

    def update(self, customer: Customer) -> None:
        self.conn.execute(
            "UPDATE customers SET name = ?, industry = ?, city = ?, email = ? WHERE customer_id = ?",
            (customer.name, customer.industry, customer.city, customer.email, customer.customer_id))

    def delete(self, customer_id: int) -> int:
        return self.conn.execute("DELETE FROM customers WHERE customer_id = ?", (customer_id,)).rowcount

    def search(self, text: str) -> list[Customer]:
        """Case-insensitive 'contains' search on name. %, _ and \\ in the input are escaped, so they
        match literally; the input is bound as data, never as SQL."""
        escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        rows = self.conn.execute(
            "SELECT * FROM customers WHERE name LIKE ? ESCAPE '\\' ORDER BY customer_id",
            (f"%{escaped}%",)).fetchall()
        return [self._to_customer(r) for r in rows]


# --------------------------------------------------------------------------- products
class SqliteProductRepository(SqliteRepository):
    _SELECT = ("SELECT p.*, c.category_name FROM products p "
               "LEFT JOIN categories c ON c.category_id = p.category_id ")

    @staticmethod
    def _to_product(row: sqlite3.Row) -> Product:
        return Product(row["product_code"], row["name"], row["unit_price"], row["stock_qty"],
                       row["category_name"], row["product_id"])

    def category_id(self, category_name: str, create: bool = True) -> int | None:
        row = self.conn.execute("SELECT category_id FROM categories WHERE category_name = ?",
                                (category_name,)).fetchone()
        if row:
            return row["category_id"]
        if not create:
            return None
        return self.conn.execute("INSERT INTO categories (category_name) VALUES (?)",
                                 (category_name,)).lastrowid

    def category_names(self) -> list[str]:
        return [r[0] for r in self.conn.execute(
            "SELECT category_name FROM categories ORDER BY category_name")]

    def add(self, product: Product) -> int:
        cat_id = self.category_id(product.category) if product.category else None
        cur = self.conn.execute(
            "INSERT INTO products (product_code, name, category_id, unit_price, stock_qty) "
            "VALUES (?, ?, ?, ?, ?)",
            (product.code, product.name, cat_id, float(product.unit_price), product.stock))
        product.product_id = cur.lastrowid
        return cur.lastrowid

    def get(self, product_id: int) -> Product | None:
        row = self.conn.execute(self._SELECT + "WHERE p.product_id = ?", (product_id,)).fetchone()
        return self._to_product(row) if row else None

    def get_by_code(self, code: str) -> Product | None:
        row = self.conn.execute(self._SELECT + "WHERE p.product_code = ?",
                                ((code or "").strip().upper(),)).fetchone()
        return self._to_product(row) if row else None

    def list_all(self) -> list[Product]:
        return [self._to_product(r) for r in self.conn.execute(self._SELECT + "ORDER BY p.product_code")]

    def update(self, product: Product) -> None:
        self.conn.execute(
            "UPDATE products SET name = ?, unit_price = ?, stock_qty = ? WHERE product_id = ?",
            (product.name, float(product.unit_price), product.stock, product.product_id))

    def update_stock(self, product: Product) -> None:
        self.conn.execute("UPDATE products SET stock_qty = ? WHERE product_id = ?",
                          (product.stock, product.product_id))

    def delete(self, product_id: int) -> int:
        return self.conn.execute("DELETE FROM products WHERE product_id = ?", (product_id,)).rowcount


# --------------------------------------------------------------------------- orders
class SqliteOrderRepository(SqliteRepository):
    def __init__(self, conn: sqlite3.Connection):
        super().__init__(conn)
        self.customers = SqliteCustomerRepository(conn)
        self.products = SqliteProductRepository(conn)

    def add(self, order: Order) -> int:
        """Insert the order header and its items. Call inside a transaction."""
        cur = self.conn.execute(
            "INSERT INTO orders (customer_id, order_date, status, discount_percent, cancel_reason) "
            "VALUES (?, ?, ?, ?, ?)",
            (order.customer.customer_id, order.order_date, order.status,
             float(order.discount_percent), order.cancel_reason))
        order.order_id = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            [(order.order_id, i.product.product_id, i.quantity, float(i.unit_price)) for i in order.items])
        return order.order_id

    def _build(self, row: sqlite3.Row, item_rows) -> Order:
        customer = self.customers.get(row["customer_id"])
        order = Order(customer, StandardDiscount(row["discount_percent"]), row["order_id"],
                      row["order_date"], row["status"], row["cancel_reason"])
        for ir in item_rows:
            product = Product(ir["product_code"], ir["name"], ir["product_price"], ir["stock_qty"],
                              ir["category_name"], ir["product_id"])
            order.add_item(product, ir["quantity"], ir["unit_price"])
        return order

    _ITEMS_SQL = ("SELECT i.order_id, i.quantity, i.unit_price, p.product_id, p.product_code, p.name, "
                  "p.unit_price AS product_price, p.stock_qty, c.category_name "
                  "FROM order_items i JOIN products p ON p.product_id = i.product_id "
                  "LEFT JOIN categories c ON c.category_id = p.category_id ")

    def get(self, order_id: int) -> Order | None:
        row = self.conn.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
        if not row:
            return None
        items = self.conn.execute(self._ITEMS_SQL + "WHERE i.order_id = ? ORDER BY i.item_id",
                                  (order_id,)).fetchall()
        return self._build(row, items)

    def get_all(self) -> list[Order]:
        """All orders with items in two queries (no query per order for items)."""
        items_by_order: dict[int, list] = {}
        for ir in self.conn.execute(self._ITEMS_SQL + "ORDER BY i.order_id, i.item_id"):
            items_by_order.setdefault(ir["order_id"], []).append(ir)
        rows = self.conn.execute("SELECT * FROM orders ORDER BY order_id").fetchall()
        return [self._build(r, items_by_order.get(r["order_id"], [])) for r in rows]

    def update(self, order: Order) -> None:
        self.conn.execute(
            "UPDATE orders SET status = ?, discount_percent = ?, cancel_reason = ? WHERE order_id = ?",
            (order.status, float(order.discount_percent), order.cancel_reason, order.order_id))

    def delete(self, order_id: int) -> int:
        """Delete an order and its items. Call inside a transaction."""
        self.conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        return self.conn.execute("DELETE FROM orders WHERE order_id = ?", (order_id,)).rowcount


# --------------------------------------------------------------------------- users
class SqliteUserRepository(SqliteRepository):
    def add(self, entity: tuple[str, str, str]) -> int:
        username, password_hash, role = entity
        return self.conn.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                                 (username, password_hash, role)).lastrowid

    def get(self, username: str) -> tuple[User, str] | None:
        row = self.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            return None
        return User(row["user_id"], row["username"], row["role"]), row["password_hash"]

    def update(self, entity: tuple[str, str]) -> None:
        username, password_hash = entity
        self.conn.execute("UPDATE users SET password_hash = ? WHERE username = ?", (password_hash, username))

    def delete(self, username: str) -> int:
        return self.conn.execute("DELETE FROM users WHERE username = ?", (username,)).rowcount
