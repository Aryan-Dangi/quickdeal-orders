"""Business-logic tier: placing, shipping and cancelling orders, reports, authentication and RBAC."""
from __future__ import annotations

import json
import logging
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path

import security
from models import (AccessDeniedError, Customer, DuplicateRecordError, NotFoundError, Order,
                    OrderStateError, Product, RecordInUseError, StandardDiscount, User)
from repository import (SqliteCustomerRepository, SqliteOrderRepository, SqliteProductRepository,
                        SqliteUserRepository, transaction)

log = logging.getLogger("quickdeal")
log.addHandler(logging.NullHandler())

CLERK_MAX_DISCOUNT = Decimal("10")  # R7b


class QuickDealService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.customers = SqliteCustomerRepository(conn)
        self.products = SqliteProductRepository(conn)
        self.orders = SqliteOrderRepository(conn)
        self.users = SqliteUserRepository(conn)

    # ------------------------------------------------------------------ authentication (B8)
    def authenticate(self, username: str, password: str) -> User | None:
        found = self.users.get((username or "").strip())
        stored = found[1] if found else security.DUMMY_HASH
        ok = security.verify_password(password or "", stored)
        if found and ok:
            log.info("User %s logged in (%s)", found[0].username, found[0].role)
            return found[0]
        log.warning("Failed login for username '%s'", (username or "").strip()[:50])
        return None

    def set_password(self, username: str, password: str) -> None:
        if len(password or "") < security.MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {security.MIN_PASSWORD_LENGTH} characters.")
        if not self.users.get(username):
            raise NotFoundError(f"User {username} not found.")
        self.users.update((username, security.hash_password(password)))
        log.info("Password set for user %s", username)

    # ------------------------------------------------------------------ customers
    def add_customer(self, name: str, email: str, industry: str | None = None,
                     city: str | None = None) -> Customer:
        customer = Customer(name, email, industry, city)  # validates input (ValueError)
        try:
            self.customers.add(customer)
        except sqlite3.IntegrityError as exc:
            if "customers.email" in str(exc):
                log.warning("Duplicate customer email rejected: %s", customer.email)
                raise DuplicateRecordError("A customer with this email already exists. No row is added.") from exc
            raise
        log.info("Customer %s added: %s", customer.customer_id, customer.name)
        return customer

    def get_customer(self, customer_id: int) -> Customer | None:
        return self.customers.get(customer_id)

    def search_customers(self, text: str) -> list[Customer]:
        return self.customers.search(text or "")

    def delete_customer(self, customer_id: int) -> None:
        try:
            with transaction(self.conn):
                if self.customers.delete(customer_id) == 0:
                    raise NotFoundError(f"Customer {customer_id} not found.")
        except sqlite3.IntegrityError as exc:
            log.error("Delete customer %s failed: %s", customer_id, exc)
            raise RecordInUseError("Customer has orders and cannot be deleted.") from exc
        log.info("Customer %s deleted", customer_id)

    # ------------------------------------------------------------------ products
    def add_product(self, code: str, name: str, category: str, unit_price, stock: int) -> Product:
        product = Product(code, name, unit_price, stock, (category or "").strip() or None)
        try:
            with transaction(self.conn):
                self.products.add(product)
        except sqlite3.IntegrityError as exc:
            if "products.product_code" in str(exc):
                log.warning("Duplicate product code rejected: %s", product.code)
                raise DuplicateRecordError(
                    f"A product with code {product.code} already exists. No row is added.") from exc
            raise
        log.info("Product %s added: %s", product.code, product.name)
        return product

    def find_product(self, code: str) -> Product | None:
        return self.products.get_by_code(code)

    def category_names(self) -> list[str]:
        return self.products.category_names()

    # ------------------------------------------------------------------ orders
    def get_order(self, order_id: int) -> Order:
        order = self.orders.get(order_id)
        if order is None:
            raise NotFoundError(f"Order {order_id} not found.")
        return order

    def place_order(self, user: User, customer_id: int, cart: dict[str, int], discount_percent=0) -> Order:
        """Create an order with status Submitted. cart maps product code -> quantity."""
        policy = StandardDiscount(discount_percent)  # R3 -> InvalidDiscountError
        if policy.percent > CLERK_MAX_DISCOUNT and not user.is_manager:  # R7b
            log.warning("Discount %s%% denied for role %s", f"{policy.percent:.2f}", user.role)
            raise AccessDeniedError("Discounts above 10% need a MANAGER login. Order not created.")
        customer = self.customers.get(customer_id)
        if customer is None:
            raise NotFoundError(f"Customer {customer_id} not found.")
        if not cart:
            raise ValueError("An order needs at least one item.")
        order = Order(customer, policy, status="Submitted")
        for code, qty in cart.items():
            product = self.products.get_by_code(code)
            if product is None:
                raise NotFoundError(f"Product {code} not found.")
            order.add_item(product, qty)  # R1 duplicate check, quantity > 0
        with transaction(self.conn):
            self.orders.add(order)
        log.info("Order %s created for customer %s, net %s", order.order_id, customer_id, f"{order.net():.2f}")
        return order

    def ship_order(self, order_id: int) -> list[tuple[str, int, int]]:
        """R6: reduce stock for every item in ONE transaction; any failure rolls everything back.

        Returns (product code, stock before, stock after) per item."""
        changes: list[tuple[str, int, int]] = []
        self.conn.execute("BEGIN IMMEDIATE")  # read and write under one lock
        try:
            order = self.get_order(order_id)
            order.ensure_can_ship()
            for item in order.items:  # item_id order
                product = item.product
                before = product.stock
                product.reduce_stock(item.quantity)  # InsufficientStockError
                self.products.update_stock(product)
                log.info("Ship order %s: %s stock %s -> %s (pending commit)",
                         order_id, product.code, before, product.stock)
                changes.append((product.code, before, product.stock))
            order.status = "Shipped"
            self.orders.update(order)
            self.conn.execute("COMMIT")
        except (OrderStateError, NotFoundError) as exc:
            self.conn.execute("ROLLBACK")
            log.warning("Ship order %s refused: %s", order_id, exc)
            raise
        except Exception as exc:
            self.conn.execute("ROLLBACK")
            log.error("Ship order %s failed: %s", order_id, exc)
            log.info("Transaction rolled back for order %s", order_id)
            raise
        log.info("Order %s shipped", order_id)
        return changes

    def check_can_cancel(self, user: User, order_id: int) -> Order:
        order = self.get_order(order_id)
        try:
            order.ensure_can_cancel(user.role)
        except AccessDeniedError:
            log.warning("Cancel of Approved order %s denied for role %s", order_id, user.role)
            raise
        return order

    def cancel_order(self, user: User, order_id: int, reason: str) -> Order:
        order = self.check_can_cancel(user, order_id)
        order.cancel(reason, user.role)  # ValueError when the reason is blank (R5)
        with transaction(self.conn):
            self.orders.update(order)
        log.info("Order %s cancelled by %s. Reason: %s", order_id, user.username, order.cancel_reason)
        return order

    # ------------------------------------------------------------------ reports (R8)
    def report_rows(self) -> list[tuple[int, str, str, Decimal, str]]:
        """(order_id, customer, status, net, priority) for every non-cancelled order."""
        return [(o.order_id, o.customer.name, o.status, o.net(), o.priority())
                for o in self.orders.get_all() if o.status != "Cancelled"]

    def report_summary(self, top: int = 3) -> dict:
        rows = self.report_rows()
        by_priority = {"High Value": 0, "Standard": 0}
        by_customer: dict[str, Decimal] = {}
        total = Decimal("0.00")
        for _, customer, _, net, priority in rows:
            total += net
            by_priority[priority] += 1
            by_customer[customer] = by_customer.get(customer, Decimal("0.00")) + net
        ranked = sorted(by_customer.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
        return {
            "generated_on": date.today().isoformat(),
            "orders_counted": len(rows),
            "total_net_value": total,
            "by_priority": by_priority,
            "top_customers": [{"customer": c, "net_value": v} for c, v in ranked],
        }

    def export_report(self, path: str | Path = "report.json") -> dict:
        summary = self.report_summary()
        Path(path).write_text(to_json(summary) + "\n", encoding="utf-8")
        log.info("Report exported to %s (%s orders, net %s)", Path(path).name,
                 summary["orders_counted"], f"{summary['total_net_value']:.2f}")
        return summary


def _json_value(value) -> str:
    if isinstance(value, Decimal):
        return f"{value:.2f}"  # money always with 2 decimals
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)}: {_json_value(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(_json_value(v) for v in value) + "]"
    return json.dumps(value)


def to_json(report: dict) -> str:
    """Readable JSON in the B9 layout; Decimal values keep 2 decimals (json.dumps would drop them)."""
    lines = []
    for key, value in report.items():
        if isinstance(value, list) and value:
            inner = ",\n".join(f"    {_json_value(v)}" for v in value)
            lines.append(f"  {json.dumps(key)}: [\n{inner}\n  ]")
        else:
            lines.append(f"  {json.dumps(key)}: {_json_value(value)}")
    return "{\n" + ",\n".join(lines) + "\n}"
