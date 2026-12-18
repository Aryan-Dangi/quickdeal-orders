"""Domain model for QuickDeal Order Manager (business-logic tier).

Classes: Product, Customer, OrderItem, Order, User, the discount policies and the custom exceptions.
Money is held as Decimal and rounded to 2 places so totals match the expected outputs exactly.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

STATUSES = ("Draft", "Submitted", "Approved", "Shipped", "Cancelled")
ROLES = ("CLERK", "MANAGER")
HIGH_VALUE_THRESHOLD = Decimal("100000")
CENT = Decimal("0.01")


def to_decimal(value) -> Decimal:
    """Convert int/float/str/Decimal to Decimal without float noise (65000.0 -> 65000.0)."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise TypeError("A boolean is not a number.")
    return Decimal(str(value).strip())


def to_money(value) -> Decimal:
    return to_decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def priority_for(net) -> str:
    """R4: net of 100,000 or more is High Value, anything lower is Standard."""
    return "High Value" if to_money(net) >= HIGH_VALUE_THRESHOLD else "Standard"


# --------------------------------------------------------------------------- exceptions
class QuickDealError(Exception):
    """Base class for every expected business error."""


class InsufficientStockError(QuickDealError):
    def __init__(self, product_name: str, available: int, requested: int):
        self.product_name = product_name
        self.available = available
        self.requested = requested
        super().__init__(
            f"Insufficient stock for {product_name}. Available: {available}, Requested: {requested}"
        )


class InvalidDiscountError(QuickDealError):
    def __init__(self, message: str = "Discount must be between 0 and 30 percent."):
        super().__init__(message)


class OrderStateError(QuickDealError):
    """An operation is not allowed for the order's current status (R5/R6)."""


class AccessDeniedError(QuickDealError):
    """The logged-in role may not perform the operation (R7b)."""


class NotFoundError(QuickDealError):
    pass


class DuplicateRecordError(QuickDealError):
    pass


class RecordInUseError(QuickDealError):
    """A delete was blocked by a foreign key (referential integrity)."""


# --------------------------------------------------------------------------- discount policies
class DiscountPolicy(ABC):
    """Abstraction / interface: every policy turns a gross amount into a net amount."""

    MIN_PERCENT = Decimal("0")
    MAX_PERCENT = Decimal("30")

    def __init__(self, percent=0):
        self._percent = self.validate_percent(percent)

    @classmethod
    def validate_percent(cls, percent) -> Decimal:
        """R3: 0 to 30 percent. A blank discount counts as 0 (R2)."""
        if percent is None or (isinstance(percent, str) and not percent.strip()):
            return Decimal("0")
        try:
            value = to_decimal(percent)
        except (InvalidOperation, ValueError, TypeError):
            raise InvalidDiscountError() from None
        if not value.is_finite() or value < cls.MIN_PERCENT or value > cls.MAX_PERCENT:
            raise InvalidDiscountError()
        return value

    @property
    def percent(self) -> Decimal:
        return self._percent

    @staticmethod
    def _apply(gross, percent: Decimal) -> Decimal:
        return to_money(to_decimal(gross) * (1 - percent / Decimal(100)))

    @abstractmethod
    def net_amount(self, gross, total_qty: int = 0) -> Decimal:
        """Return the net amount for a gross value and the order's total quantity."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._percent})"


class StandardDiscount(DiscountPolicy):
    """Net = gross x (1 - percent/100)."""

    def net_amount(self, gross, total_qty: int = 0) -> Decimal:
        return self._apply(gross, self.percent)


class BulkOrderDiscount(StandardDiscount):
    """Same as Standard, plus an extra percent when the total quantity reaches min_qty (overriding)."""

    def __init__(self, percent=0, min_qty: int = 20, extra=2):
        super().__init__(percent)
        self.min_qty = min_qty
        self.extra = to_decimal(extra)

    def net_amount(self, gross, total_qty: int = 0) -> Decimal:
        percent = self.percent + (self.extra if total_qty >= self.min_qty else Decimal("0"))
        return self._apply(gross, percent)

    def __repr__(self) -> str:
        return f"BulkOrderDiscount({self.percent}, min_qty={self.min_qty}, extra={self.extra})"


# --------------------------------------------------------------------------- entities
class Product:
    """Stock is private (name-mangled) and only changes through reduce_stock()."""

    def __init__(self, code: str, name: str, unit_price, stock: int = 0,
                 category: str | None = None, product_id: int | None = None):
        code = (code or "").strip().upper()
        if not code:
            raise ValueError("Product code is required.")
        if not name or not name.strip():
            raise ValueError("Product name is required.")
        try:
            price = to_decimal(unit_price)
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("Unit price must be a number.") from None
        if not price.is_finite() or price <= 0:
            raise ValueError("Unit price must be greater than 0.")
        if isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
            raise ValueError("Stock must be a whole number of 0 or more.")
        self.product_id = product_id
        self.code = code
        self.name = name.strip()
        self.unit_price = price
        self.category = category
        self.__stock = stock  # private

    @property
    def stock(self) -> int:
        return self.__stock

    def reduce_stock(self, qty: int) -> int:
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValueError("Quantity must be greater than 0.")
        if qty > self.__stock:
            raise InsufficientStockError(self.name, self.__stock, qty)
        self.__stock -= qty
        return self.__stock

    def __str__(self) -> str:
        return f"{self.code} | {self.name} | {self.unit_price:.2f} | stock {self.__stock}"


class Customer:
    def __init__(self, name: str, email: str, industry: str | None = None,
                 city: str | None = None, customer_id: int | None = None):
        if not name or not name.strip():
            raise ValueError("Customer name is required.")
        email = (email or "").strip()
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise ValueError("Email must contain @ (for example name@company.example).")
        self.customer_id = customer_id
        self.name = name.strip()
        self.email = email
        self.industry = (industry or "").strip() or None
        self.city = (city or "").strip() or None

    def __str__(self) -> str:
        return f"{self.customer_id} | {self.name} | {self.industry or ''} | {self.city or ''}"


class OrderItem:
    def __init__(self, product: Product, quantity: int = 1, unit_price=None):
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("Quantity must be greater than 0.")
        self.product = product
        self.quantity = quantity
        self.unit_price = to_decimal(unit_price) if unit_price is not None else product.unit_price

    def line_total(self) -> Decimal:
        return to_money(self.unit_price * self.quantity)

    def __str__(self) -> str:
        return (f"{self.product.code} {self.product.name} x {self.quantity} @ "
                f"{self.unit_price:.2f} = {self.line_total():.2f}")


class Order:
    """Composition: an Order holds its OrderItems in a dict keyed by product code (R1)."""

    def __init__(self, customer: Customer, discount_policy: DiscountPolicy | None = None,
                 order_id: int | None = None, order_date: str | None = None,
                 status: str = "Draft", cancel_reason: str | None = None):
        if customer is None:
            raise ValueError("An order needs a customer.")
        if status not in STATUSES:
            raise ValueError(f"Unknown status {status}.")
        self.customer = customer
        self.discount_policy = discount_policy or StandardDiscount(0)
        self.order_id = order_id
        self.order_date = order_date or date.today().isoformat()
        self.status = status
        self.cancel_reason = cancel_reason
        self._items: dict[str, OrderItem] = {}

    # -- items
    def add_item(self, product: Product, qty: int = 1, unit_price=None) -> OrderItem:
        if product.code in self._items:
            raise ValueError(f"Duplicate product {product.code} in order")
        item = OrderItem(product, qty, unit_price)
        self._items[product.code] = item
        return item

    @property
    def items(self) -> list[OrderItem]:
        return list(self._items.values())

    def total_qty(self) -> int:
        return sum(item.quantity for item in self._items.values())

    # -- amounts (R2, R4)
    @property
    def discount_percent(self) -> Decimal:
        return self.discount_policy.percent

    def gross(self) -> Decimal:
        return to_money(sum((item.line_total() for item in self._items.values()), Decimal("0")))

    def net(self) -> Decimal:
        return self.discount_policy.net_amount(self.gross(), self.total_qty())

    def priority(self) -> str:
        return priority_for(self.net())

    # -- state rules (R5, R6, R7b)
    def ensure_can_ship(self) -> None:
        label = self.order_id if self.order_id is not None else "(new)"
        if self.status == "Shipped":
            raise OrderStateError(f"Order {label} is already Shipped.")
        if self.status == "Cancelled":
            raise OrderStateError(f"Order {label} is Cancelled and cannot be shipped.")
        if self.status == "Draft":
            raise OrderStateError(f"Order {label} is Draft and must be Submitted before shipping.")
        if not self._items:
            raise OrderStateError(f"Order {label} has no items.")

    def ensure_can_cancel(self, role: str) -> None:
        label = self.order_id if self.order_id is not None else "(new)"
        if self.status == "Shipped":
            raise OrderStateError(f"Order {label} is Shipped and cannot be cancelled.")
        if self.status == "Cancelled":
            raise OrderStateError(f"Order {label} is already Cancelled.")
        if self.status == "Approved" and role != "MANAGER":
            raise AccessDeniedError("Only a MANAGER can cancel an Approved order.")

    def cancel(self, reason: str, role: str) -> None:
        self.ensure_can_cancel(role)
        reason = (reason or "").strip()
        if not reason:
            raise ValueError("A cancellation reason is required.")
        self.status = "Cancelled"
        self.cancel_reason = reason

    def __str__(self) -> str:
        label = self.order_id if self.order_id is not None else "(new)"
        return (f"Order {label} | {self.customer.name} | {self.status} | "
                f"Gross {self.gross():.2f} | Discount {self.discount_percent:.2f}% | "
                f"Net {self.net():.2f} | {self.priority()}")


@dataclass(frozen=True)
class User:
    user_id: int
    username: str
    role: str

    @property
    def is_manager(self) -> bool:
        return self.role == "MANAGER"
