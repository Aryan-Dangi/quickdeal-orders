"""Presentation tier: login and menu for QuickDeal Order Manager.

Usage:
    python main.py --init                 create quickdeal.db from schema.sql + seed.sql, then set passwords
    python main.py --set-password meera   set or change a user's password
    python main.py                        log in and use the menu
"""
from __future__ import annotations

import argparse
import getpass
import logging
import sqlite3
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from models import (AccessDeniedError, DiscountPolicy, DuplicateRecordError, InsufficientStockError,
                    InvalidDiscountError, NotFoundError, OrderStateError, QuickDealError, User)
from repository import connect, create_schema
from service import QuickDealService

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = BASE_DIR / "quickdeal.db"
DEFAULT_LOG = BASE_DIR / "app.log"
DEFAULT_REPORT = BASE_DIR / "report.json"
MAX_LOGIN_ATTEMPTS = 3

MENU = """
========= QuickDeal Order Manager =========
1 Add customer        6 View order
2 Add product         7 Reports
3 Place order         8 Search customer
4 Ship order          9 Export report (JSON)
5 Cancel order        0 Exit"""

log = logging.getLogger("quickdeal")


def configure_logging(log_path: Path = DEFAULT_LOG) -> None:
    """INFO / WARN / ERROR lines to app.log: '2026-12-01 10:15:02 | INFO | message'."""
    logging.addLevelName(logging.WARNING, "WARN")
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)


class ConsoleIO:
    """Real console. When input is piped (not a terminal) the typed value is echoed so a saved
    transcript shows what was entered; passwords are echoed as ********."""

    def __init__(self):
        self.interactive = sys.stdin.isatty()

    def ask(self, prompt: str) -> str:
        value = input(prompt)
        if not self.interactive:
            print(value)
        return value

    def ask_secret(self, prompt: str) -> str:
        if self.interactive:
            return getpass.getpass(prompt)
        value = input(prompt)
        print("********")
        return value

    def say(self, text: str = "") -> None:
        print(text)


class QuickDealApp:
    def __init__(self, service: QuickDealService, io, report_path: Path = DEFAULT_REPORT):
        self.service = service
        self.io = io
        self.report_path = Path(report_path)
        self.user: User | None = None

    # ------------------------------------------------------------------ small reusable input helpers
    def ask_text(self, prompt: str, required: bool = True, max_len: int = 100) -> str:
        while True:
            value = self.io.ask(prompt).strip()
            if not value and required:
                self.io.say("This field is required.")
            elif len(value) > max_len:
                self.io.say(f"Please keep it under {max_len} characters.")
            else:
                return value

    def ask_int(self, prompt: str, minimum: int = 0, label: str = "number", allow_blank: bool = False) -> int | None:
        while True:
            raw = self.io.ask(prompt).strip()
            if not raw and allow_blank:
                return None
            try:
                value = int(raw)
            except ValueError:
                self.io.say(f"'{raw}' is not a valid {label}. Please enter a whole number"
                            f"{' greater than 0' if minimum == 1 else f' of {minimum} or more'}.")
                continue
            if value < minimum:
                self.io.say(f"Please enter a whole number{' greater than 0' if minimum == 1 else f' of {minimum} or more'}.")
                continue
            return value

    def ask_amount(self, prompt: str) -> Decimal:
        while True:
            raw = self.io.ask(prompt).strip().replace(",", "")
            try:
                value = Decimal(raw)
                if value.is_finite() and value > 0:
                    return value
            except InvalidOperation:
                pass
            self.io.say(f"'{raw}' is not a valid amount. Please enter a number greater than 0.")

    def ask_discount(self, prompt: str) -> Decimal:
        while True:
            raw = self.io.ask(prompt).strip()
            try:
                return DiscountPolicy.validate_percent(raw)  # blank counts as 0 (R2)
            except InvalidDiscountError as exc:
                self.io.say(str(exc))

    # ------------------------------------------------------------------ login
    def login(self) -> User | None:
        for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
            username = self.io.ask("Username: ").strip()
            password = self.io.ask_secret("Password: ")
            user = self.service.authenticate(username, password)
            if user:
                self.io.say(f"Welcome, {user.username} ({user.role})")
                return user
            self.io.say(f"Invalid username or password. (Attempt {attempt} of {MAX_LOGIN_ATTEMPTS})")
        self.io.say("Too many failed attempts. Goodbye.")
        log.warning("Login locked out after %s failed attempts", MAX_LOGIN_ATTEMPTS)
        return None

    def run(self) -> int:
        try:
            self.user = self.login()
            if not self.user:
                return 1
            self.menu_loop()
        except (EOFError, KeyboardInterrupt):
            self.io.say("\nGoodbye.")
        return 0

    def menu_loop(self) -> None:
        actions = {
            "1": self.add_customer, "2": self.add_product, "3": self.place_order,
            "4": self.ship_order, "5": self.cancel_order, "6": self.view_order,
            "7": self.reports, "8": self.search_customer, "9": self.export_report,
        }
        while True:
            self.io.say(MENU)
            choice = self.io.ask("Choice: ").strip()
            if choice == "0":
                self.io.say("Goodbye.")
                log.info("User %s logged out", self.user.username)
                return
            action = actions.get(choice)
            if action is None:
                self.io.say("Please choose a number from 0 to 9.")
                continue
            try:
                action()
            except QuickDealError as exc:  # safety net; each action handles its expected errors
                self.io.say(f"[ERROR] {exc}")
            except sqlite3.Error as exc:
                log.error("Database error in menu option %s: %s", choice, exc)
                self.io.say("[ERROR] A database error occurred. Details are in app.log.")

    # ------------------------------------------------------------------ 1 Add customer
    def add_customer(self) -> None:
        name = self.ask_text("Customer name: ")
        industry = self.ask_text("Industry (optional): ", required=False)
        city = self.ask_text("City (optional): ", required=False)
        while True:
            email = self.ask_text("Email: ")
            if "@" in email and not email.startswith("@") and not email.endswith("@"):
                break
            self.io.say("Email must contain @ (for example name@company.example).")
        try:
            customer = self.service.add_customer(name, email, industry, city)
        except DuplicateRecordError as exc:
            self.io.say(str(exc))
            return
        self.io.say(f"Customer {customer.customer_id} added: {customer.name}")

    # ------------------------------------------------------------------ 2 Add product
    def add_product(self) -> None:
        code = self.ask_text("Product code: ", max_len=20).upper()
        name = self.ask_text("Product name: ")
        self.io.say("Categories: " + ", ".join(self.service.category_names()))
        category = self.ask_text("Category (existing or new): ", max_len=50)
        price = self.ask_amount("Unit price: ")
        stock = self.ask_int("Opening stock: ", minimum=0, label="stock quantity")
        try:
            product = self.service.add_product(code, name, category, price, stock)
        except DuplicateRecordError as exc:
            self.io.say(str(exc))
            return
        self.io.say(f"Product {product.code} added: {product.name}")

    # ------------------------------------------------------------------ 3 Place order
    def place_order(self) -> None:
        while True:
            customer_id = self.ask_int("Customer ID: ", minimum=1, label="customer ID")
            customer = self.service.get_customer(customer_id)
            if customer:
                break
            self.io.say(f"No customer with ID {customer_id}.")
        cart: dict[str, int] = {}   # product code -> quantity
        seen: set[str] = set()      # catches duplicate product codes (R1)
        while True:
            code = self.io.ask("Product code (blank to finish): ").strip().upper()
            if not code:
                if cart:
                    break
                self.io.say("An order needs at least one item.")
                continue
            if code in seen:
                self.io.say(f"Product {code} is already in this order. A product appears only once.")
                continue
            if self.service.find_product(code) is None:
                self.io.say(f"No product with code {code}.")
                continue
            cart[code] = self.ask_int("Quantity: ", minimum=1, label="quantity")
            seen.add(code)
        discount = self.ask_discount("Discount % (blank = 0): ")
        try:
            order = self.service.place_order(self.user, customer.customer_id, cart, discount)
        except AccessDeniedError as exc:
            self.io.say(f"[DENIED] {exc}")
            return
        self.io.say(f"Order {order.order_id} created for {order.customer.name}")
        self.io.say(f"Gross {order.gross():.2f} | Discount {order.discount_percent:.2f}%")
        self.io.say(f"Net {order.net():.2f} | {order.priority()} | {order.status}")

    # ------------------------------------------------------------------ 4 Ship order
    def ship_order(self) -> None:
        order_id = self.ask_int("Order ID: ", minimum=1, label="order ID")
        try:
            changes = self.service.ship_order(order_id)
        except InsufficientStockError as exc:
            self.io.say(f"[ERROR] {exc}")
            self.io.say("Transaction rolled back.")
            order = self.service.get_order(order_id)
            self.io.say(f"Order {order_id} remains {order.status}.")
            self.io.say("Stock unchanged: " + ", ".join(f"{i.product.code} = {i.product.stock}" for i in order.items))
            return
        except OrderStateError as exc:
            self.io.say(f"[ERROR] OrderStateError: {exc}")
            return
        except NotFoundError as exc:
            self.io.say(f"[ERROR] {exc}")
            return
        self.io.say(f"Order {order_id} shipped.")
        self.io.say("Stock updated:")
        for code, before, after in changes:
            self.io.say(f"  {code}: {before} -> {after}")

    # ------------------------------------------------------------------ 5 Cancel order
    def cancel_order(self) -> None:
        order_id = self.ask_int("Order ID: ", minimum=1, label="order ID")
        try:
            self.service.check_can_cancel(self.user, order_id)
        except AccessDeniedError as exc:
            self.io.say(f"[DENIED] {exc}")
            return
        except (OrderStateError, NotFoundError) as exc:
            self.io.say(f"[ERROR] {exc}")
            return
        while True:
            reason = self.io.ask("Reason: ").strip()
            if reason:
                break
            self.io.say("A cancellation reason is required.")
        self.service.cancel_order(self.user, order_id, reason)
        self.io.say(f"Order {order_id} cancelled.")

    # ------------------------------------------------------------------ 6 View order
    def view_order(self) -> None:
        order_id = self.ask_int("Order ID: ", minimum=1, label="order ID")
        try:
            order = self.service.get_order(order_id)
        except NotFoundError as exc:
            self.io.say(f"[ERROR] {exc}")
            return
        self.io.say(f"Order {order.order_id} | {order.order_date} | {order.customer.name} | {order.status}")
        for item in order.items:
            self.io.say(f"  {item}")
        self.io.say(f"Gross {order.gross():.2f} | Discount {order.discount_percent:.2f}% | "
                    f"Net {order.net():.2f} | {order.priority()}")
        if order.cancel_reason:
            self.io.say(f"Cancel reason: {order.cancel_reason}")

    # ------------------------------------------------------------------ 7 Reports
    def reports(self) -> None:
        summary = self.service.report_summary()
        bp = summary["by_priority"]
        self.io.say(f"Total net value (excl. cancelled): {summary['total_net_value']:.2f}")
        self.io.say(f"Orders counted: {summary['orders_counted']}")
        self.io.say(f"High Value: {bp['High Value']} | Standard: {bp['Standard']}")
        rows = self.service.report_rows()  # list of tuples
        self.io.say(f"{'Order':<6} {'Customer':<20} {'Status':<10} {'Net':>12}  Priority")
        for order_id, customer, status, net, priority in rows:
            self.io.say(f"{order_id:<6} {customer:<20} {status:<10} {net:>12.2f}  {priority}")

    # ------------------------------------------------------------------ 8 Search customer
    def search_customer(self) -> None:
        text = self.io.ask("Search text: ").strip()
        customers = self.service.search_customers(text) if text else []
        if not customers:
            self.io.say("No customers found.")
            return
        for c in customers:
            self.io.say(str(c))

    # ------------------------------------------------------------------ 9 Export report
    def export_report(self) -> None:
        self.service.export_report(self.report_path)
        self.io.say(f"{self.report_path.name} written.")


# ---------------------------------------------------------------------- command line
def _ask_new_password(io: ConsoleIO, username: str) -> str:
    while True:
        first = io.ask_secret(f"New password for {username}: ")
        second = io.ask_secret("Repeat password: ")
        if first != second:
            io.say("Passwords do not match. Try again.")
        elif len(first) < 8:
            io.say("Password must be at least 8 characters.")
        else:
            return first


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="QuickDeal Order Manager")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="SQLite database file (default quickdeal.db)")
    parser.add_argument("--init", action="store_true", help="create the database from schema.sql and seed.sql")
    parser.add_argument("--set-password", metavar="USERNAME", help="set a user's password")
    parser.add_argument("--report", default=str(DEFAULT_REPORT), help="path for menu option 9 (report.json)")
    args = parser.parse_args(argv)

    configure_logging(Path(args.db).resolve().parent / "app.log")
    io = ConsoleIO()
    db_path = Path(args.db)

    if args.init:
        if db_path.exists():
            if io.ask(f"{db_path.name} exists. Recreate it from seed data? (yes/no): ").strip().lower() != "yes":
                io.say("Nothing changed.")
                return 0
        # Build into a temp file and rename only on success, so a failed init never leaves an
        # empty database behind (see docs/10_debugging_log.md, entry 2).
        tmp_path = db_path.with_name(db_path.name + ".tmp")
        tmp_path.unlink(missing_ok=True)
        conn = connect(tmp_path)
        try:
            create_schema(conn)
        except (OSError, sqlite3.Error) as exc:
            conn.close()
            tmp_path.unlink(missing_ok=True)
            log.error("Database init failed: %s", exc)
            io.say(f"[ERROR] Could not create the database: {exc}")
            return 1
        conn.close()
        db_path.unlink(missing_ok=True)
        tmp_path.rename(db_path)
        log.info("Database %s created from schema.sql and seed.sql", db_path.name)
        io.say(f"{db_path.name} created. Set passwords for the seeded users:")
        service = QuickDealService(connect(db_path))
        for username in ("meera", "karthik"):
            service.set_password(username, _ask_new_password(io, username))
        io.say("Done. Run: python main.py")
        return 0

    if not db_path.exists():
        io.say(f"{db_path.name} not found. Run: python main.py --init")
        return 1
    conn = connect(db_path)
    if conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'users'").fetchone()[0] == 0:
        io.say(f"{db_path.name} has no QuickDeal tables. Run: python main.py --init")
        return 1
    service = QuickDealService(conn)

    if args.set_password:
        try:
            service.set_password(args.set_password, _ask_new_password(io, args.set_password))
        except NotFoundError as exc:
            io.say(str(exc))
            return 1
        io.say(f"Password updated for {args.set_password}.")
        return 0

    return QuickDealApp(service, io, Path(args.report)).run()


if __name__ == "__main__":
    sys.exit(main())
