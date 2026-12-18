"""Unit and integration tests for QuickDeal Order Manager.

Every database test uses a fresh in-memory SQLite database (:memory:) seeded from schema.sql + seed.sql.
Run from the project folder:  python -m unittest -v
"""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import security  # noqa: E402
from main import QuickDealApp  # noqa: E402
from models import (AccessDeniedError, BulkOrderDiscount, Customer, DuplicateRecordError, InsufficientStockError,  # noqa: E402
                    InvalidDiscountError, Order, OrderStateError, Product, RecordInUseError,
                    StandardDiscount, User, priority_for)
from repository import connect, create_schema  # noqa: E402
from service import QuickDealService  # noqa: E402

MEERA = User(1, "meera", "CLERK")
KARTHIK = User(2, "karthik", "MANAGER")
TEST_PASSWORD = "unit-test-only-pw"  # used only inside the in-memory test database


def seeded_service() -> QuickDealService:
    conn = connect(":memory:")
    create_schema(conn)
    return QuickDealService(conn)


def stock(service: QuickDealService, code: str) -> int:
    return service.find_product(code).stock


class ScriptedIO:
    """Feeds scripted answers to the app and records everything it prints."""

    def __init__(self, answers: list[str]):
        self.answers = list(answers)
        self.output: list[str] = []

    def ask(self, prompt: str) -> str:
        if not self.answers:
            raise EOFError
        return self.answers.pop(0)

    ask_secret = ask

    def say(self, text: str = "") -> None:
        self.output.extend(str(text).split("\n"))


# ------------------------------------------------------------------------------ model tests
class DiscountPolicyTests(unittest.TestCase):
    def test_tc01_standard_discount(self):
        self.assertEqual(StandardDiscount(5).net_amount(134000), Decimal("127300.00"))

    def test_tc04_invalid_discount(self):
        with self.assertRaises(InvalidDiscountError) as ctx:
            StandardDiscount(35)
        self.assertEqual(str(ctx.exception), "Discount must be between 0 and 30 percent.")
        for bad in (-1, "abc", "nan"):
            with self.assertRaises(InvalidDiscountError):
                StandardDiscount(bad)

    def test_tc02_bulk_discount_applies(self):
        self.assertEqual(BulkOrderDiscount().net_amount(50000, 20), Decimal("49000.00"))

    def test_tc03_bulk_discount_does_not_apply(self):
        self.assertEqual(BulkOrderDiscount().net_amount(50000, 19), Decimal("50000.00"))

    def test_polymorphism_same_call_different_policies(self):
        policies = [StandardDiscount(10), BulkOrderDiscount(5)]
        self.assertEqual([p.net_amount(100000, 25) for p in policies],
                         [Decimal("90000.00"), Decimal("93000.00")])

    def test_bulk_validates_percent(self):
        with self.assertRaises(InvalidDiscountError):
            BulkOrderDiscount(31)

    def test_blank_discount_counts_as_zero(self):
        self.assertEqual(StandardDiscount(None).percent, Decimal("0"))
        self.assertEqual(StandardDiscount("").net_amount(43000), Decimal("43000.00"))


class ProductTests(unittest.TestCase):
    def test_tc05_reduce_stock(self):
        keyboard = Product("P003", "Mechanical Keyboard", 3500, 120)
        keyboard.reduce_stock(10)
        self.assertEqual(keyboard.stock, 110)

    def test_tc06_insufficient_stock_keeps_stock(self):
        laptop = Product("P001", "Laptop Pro 14", 65000, 40)
        with self.assertRaises(InsufficientStockError) as ctx:
            laptop.reduce_stock(50)
        self.assertEqual(str(ctx.exception), "Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50")
        self.assertEqual(laptop.stock, 40)

    def test_stock_is_encapsulated(self):
        laptop = Product("P001", "Laptop Pro 14", 65000, 40)
        with self.assertRaises(AttributeError):
            laptop.stock = 999  # read-only property
        self.assertFalse(hasattr(laptop, "__stock"))

    def test_constructor_validation(self):
        with self.assertRaises(ValueError):
            Product("P009", "Bad", -5, 1)
        with self.assertRaises(ValueError):
            Customer("Zenith", "no-at-sign.example")


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.apex = Customer("Apex Solutions", "accounts@apex.example", "IT Services", "Chennai", 1)
        self.laptop = Product("P001", "Laptop Pro 14", 65000, 40)
        self.mouse = Product("P002", "Wireless Mouse", 800, 200)

    def test_b4_sample_order_amounts(self):
        order = Order(self.apex, StandardDiscount(5))
        order.add_item(self.laptop, 2)
        order.add_item(self.mouse, 5)
        self.assertEqual((order.gross(), order.net(), order.priority()),
                         (Decimal("134000.00"), Decimal("127300.00"), "High Value"))

    def test_tc07_duplicate_item(self):
        order = Order(self.apex, StandardDiscount(5))
        order.add_item(self.mouse, 5)
        with self.assertRaises(ValueError) as ctx:
            order.add_item(self.mouse, 1)
        self.assertEqual(str(ctx.exception), "Duplicate product P002 in order")

    def test_quantity_must_be_positive(self):
        order = Order(self.apex)
        with self.assertRaises(ValueError):
            order.add_item(self.laptop, 0)

    def test_tc10_priority_label(self):
        self.assertEqual(priority_for(Decimal("99999.99")), "Standard")
        self.assertEqual(priority_for(Decimal("100000.00")), "High Value")


# ------------------------------------------------------------------------------ database tests
class SeedAndConstraintTests(unittest.TestCase):
    def setUp(self):
        self.svc = seeded_service()
        self.conn = self.svc.conn

    def test_control_totals(self):
        q = lambda sql: self.conn.execute(sql).fetchone()  # noqa: E731
        self.assertEqual(q("SELECT COUNT(*) FROM orders")[0], 6)
        self.assertEqual(tuple(q("SELECT COUNT(*), SUM(quantity) FROM order_items")), (11, 66))
        self.assertEqual(q("SELECT SUM(quantity * unit_price) FROM order_items")[0], 484500)

    def test_constraints(self):
        cases = [
            ("INSERT INTO products (product_code, name, category_id, unit_price) VALUES ('P900', 'X', 1, -5)",
             "CHECK constraint failed"),
            ("INSERT INTO products (product_code, name, category_id, unit_price) VALUES ('P001', 'X', 1, 10)",
             "UNIQUE constraint failed: products.product_code"),
            ("INSERT INTO orders (customer_id, order_date) VALUES (99, '2026-12-01')",
             "FOREIGN KEY constraint failed"),
            ("INSERT INTO orders (customer_id, order_date, discount_percent) VALUES (1, '2026-12-01', 35)",
             "CHECK constraint failed"),
            ("INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (1001, 1, 1, 65000)",
             "UNIQUE constraint failed: order_items.order_id, order_items.product_id"),
        ]
        for sql, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(sqlite3.IntegrityError) as ctx:
                    self.conn.execute(sql)
                self.assertIn(expected, str(ctx.exception))

    def test_tc09_foreign_key_protects_customer(self):
        with self.assertRaises(RecordInUseError) as ctx:
            self.svc.delete_customer(1)
        self.assertEqual(str(ctx.exception), "Customer has orders and cannot be deleted.")
        self.assertIsNotNone(self.svc.get_customer(1))

    def test_duplicate_email_adds_no_row(self):
        with self.assertRaises(DuplicateRecordError) as ctx:
            self.svc.add_customer("Apex Trading", "accounts@apex.example")
        self.assertEqual(str(ctx.exception), "A customer with this email already exists. No row is added.")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0], 4)


class OrderServiceTests(unittest.TestCase):
    def setUp(self):
        self.svc = seeded_service()

    def test_tc08_rollback_on_failed_shipping(self):
        order = self.svc.place_order(MEERA, 1, {"P003": 3, "P001": 50}, 0)
        with self.assertRaises(InsufficientStockError):
            self.svc.ship_order(order.order_id)
        self.assertEqual(stock(self.svc, "P003"), 120)  # original stock
        self.assertEqual(stock(self.svc, "P001"), 40)
        self.assertEqual(self.svc.get_order(order.order_id).status, "Submitted")

    def test_ship_reduces_stock_and_second_ship_fails(self):
        changes = self.svc.ship_order(1002)
        self.assertEqual(changes, [("P003", 120, 110), ("P002", 200, 190)])
        with self.assertRaises(OrderStateError) as ctx:
            self.svc.ship_order(1002)
        self.assertEqual(str(ctx.exception), "Order 1002 is already Shipped.")

    def test_place_order_s4_values(self):
        order = self.svc.place_order(MEERA, 2, {"P003": 3, "P002": 4}, 5)
        self.assertEqual((order.order_id, order.gross(), order.net(), order.priority(), order.status),
                         (1007, Decimal("13700.00"), Decimal("13015.00"), "Standard", "Submitted"))

    def test_rbac_discount_clerk_denied_manager_allowed(self):
        with self.assertRaises(AccessDeniedError):
            self.svc.place_order(MEERA, 1, {"P001": 1}, 20)
        self.assertIsNone(self.svc.orders.get(1007))  # nothing created, id not consumed
        order = self.svc.place_order(KARTHIK, 1, {"P001": 1}, 20)
        self.assertEqual(order.order_id, 1007)

    def test_cancel_rules(self):
        with self.assertRaises(OrderStateError):
            self.svc.cancel_order(MEERA, 1001, "Too late")  # Shipped
        with self.assertRaises(ValueError):
            self.svc.cancel_order(MEERA, 1002, "   ")       # reason required
        self.svc.conn.execute("UPDATE orders SET status = 'Approved' WHERE order_id = 1005")
        with self.assertRaises(AccessDeniedError):
            self.svc.cancel_order(MEERA, 1005, "Budget cut")
        self.assertEqual(self.svc.cancel_order(KARTHIK, 1005, "Budget cut").status, "Cancelled")

    def test_report_summary_s3(self):
        summary = self.svc.report_summary()
        self.assertEqual(summary["total_net_value"], Decimal("403550.00"))
        self.assertEqual(summary["orders_counted"], 5)
        self.assertEqual(summary["by_priority"], {"High Value": 2, "Standard": 3})


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.svc = seeded_service()

    def test_sql_injection_text_is_plain_data(self):
        self.assertEqual(self.svc.search_customers("' OR '1'='1"), [])
        self.assertEqual([c.name for c in self.svc.search_customers("nov")], ["Nova Healthcare"])
        self.assertEqual(self.svc.search_customers("%"), [])  # wildcard matched literally

    def test_salted_hashes_differ_for_same_password(self):
        self.svc.set_password("meera", TEST_PASSWORD)
        self.svc.set_password("karthik", TEST_PASSWORD)
        hashes = [r[0] for r in self.svc.conn.execute("SELECT password_hash FROM users ORDER BY user_id")]
        self.assertNotEqual(hashes[0], hashes[1])
        self.assertTrue(all(h.startswith("pbkdf2_sha256$") and len(h) > 100 for h in hashes))
        self.assertNotIn(TEST_PASSWORD, "".join(hashes))
        self.assertEqual(self.svc.authenticate("meera", TEST_PASSWORD), MEERA)
        self.assertIsNone(self.svc.authenticate("meera", "wrong123"))

    def test_seeded_users_are_locked_until_password_set(self):
        self.assertFalse(security.verify_password("", "!"))
        self.assertIsNone(self.svc.authenticate("karthik", ""))


# ------------------------------------------------------------------------------ integration test
class ScenarioS1toS11Test(unittest.TestCase):
    """Runs acceptance scenario S1-S11 through the real menu on a freshly seeded database."""

    def test_scenario_s1_to_s11(self):
        svc = seeded_service()
        svc.set_password("meera", TEST_PASSWORD)
        answers = [
            "meera", "wrong123",                                  # S1
            "meera", TEST_PASSWORD,                               # S2
            "7",                                                  # S3
            "3", "2", "P003", "3", "P002", "4", "", "5",          # S4
            "3", "1", "P001", "1", "", "20",                      # S5
            "8", "nov",                                           # S6
            "4", "1002",                                          # S7
            "3", "1", "P003", "3", "P001", "50", "", "0",         # S8
            "4", "1008",                                          # S9
            "5", "1007", "", "Customer changed requirements",     # S10
            "9",                                                  # S11
            "0",
        ]
        io = ScriptedIO(answers)
        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "report.json"
            QuickDealApp(svc, io, report_path).run()
            report = json.loads(report_path.read_text(encoding="utf-8"))

        out = io.output
        expected_lines = [
            "Invalid username or password. (Attempt 1 of 3)",                      # S1
            "Welcome, meera (CLERK)",                                              # S2
            "Total net value (excl. cancelled): 403550.00", "Orders counted: 5",   # S3
            "High Value: 2 | Standard: 3",
            "Order 1007 created for BrightEdge Retail",                            # S4
            "Gross 13700.00 | Discount 5.00%", "Net 13015.00 | Standard | Submitted",
            "[DENIED] Discounts above 10% need a MANAGER login. Order not created.",  # S5
            "3 | Nova Healthcare | Healthcare | Coimbatore",                       # S6
            "Order 1002 shipped.", "Stock updated:", "  P003: 120 -> 110", "  P002: 200 -> 190",  # S7
            "Order 1008 created for Apex Solutions",                               # S8
            "Gross 3260500.00 | Discount 0.00%", "Net 3260500.00 | High Value | Submitted",
            "[ERROR] Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50",  # S9
            "Transaction rolled back.", "Order 1008 remains Submitted.",
            "Stock unchanged: P003 = 110, P001 = 40",
            "A cancellation reason is required.", "Order 1007 cancelled.",         # S10
            "report.json written.",                                                # S11
        ]
        position = -1
        for line in expected_lines:  # each line present, in scenario order
            self.assertIn(line, out[position + 1:], f"missing or out of order: {line!r}")
            position = out.index(line, position + 1)

        # final stock and statuses
        self.assertEqual({c: stock(svc, c) for c in ("P001", "P002", "P003")},
                         {"P001": 40, "P002": 190, "P003": 110})
        statuses = {oid: svc.get_order(oid).status for oid in (1002, 1007, 1008)}
        self.assertEqual(statuses, {1002: "Shipped", 1007: "Cancelled", 1008: "Submitted"})

        # report.json (B9)
        self.assertEqual(report["orders_counted"], 6)
        self.assertEqual(report["total_net_value"], 3664050.00)
        self.assertEqual(report["by_priority"], {"High Value": 3, "Standard": 3})
        self.assertEqual(report["top_customers"], [
            {"customer": "Apex Solutions", "net_value": 3387800.00},
            {"customer": "Nova Healthcare", "net_value": 114750.00},
            {"customer": "BrightEdge Retail", "net_value": 85500.00},
        ])


if __name__ == "__main__":
    unittest.main()
