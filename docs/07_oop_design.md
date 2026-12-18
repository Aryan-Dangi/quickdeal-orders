# 7. Object-Oriented Design (B4)

| Class (file) | What it does | OOP concept |
|---|---|---|
| `DiscountPolicy` (models.py) | Abstract base class (`ABC`) with abstract `net_amount(gross, total_qty)`; validates 0 to 30 percent | Abstraction, interface |
| `StandardDiscount(percent)` | Net = gross x (1 - percent/100); raises `InvalidDiscountError` outside 0 to 30 | Inheritance, overriding |
| `BulkOrderDiscount(percent=0, min_qty=20, extra=2)` | Subclass of StandardDiscount; adds 2 percent when total quantity is 20 or more | Inheritance, overriding, polymorphism |
| `Product` | Stock held in private `self.__stock` (name-mangled), exposed read-only via `@property stock`; `reduce_stock(qty)` raises `InsufficientStockError` | Encapsulation, access modifiers (public / `_protected` / `__private`) |
| `Customer`, `OrderItem` | Constructors validate input (email contains @, quantity above 0); `line_total()` | Constructors |
| `Order` | Holds `dict[product_code, OrderItem]`; `add_item(product, qty=1)`, `gross()`, `net()`, `priority()`, `__str__` | Default arguments (Python's overloading style), composition, dunder override |
| `Repository` + `SqliteCustomer/Product/Order/UserRepository` (repository.py) | Abstract `add / get / update / delete`, implemented for SQLite | Interfaces, overriding |
| `QuickDealError` -> `InsufficientStockError`, `InvalidDiscountError`, `OrderStateError`, `AccessDeniedError`, `NotFoundError`, `DuplicateRecordError`, `RecordInUseError` | Custom exceptions | Exception hierarchy |

Polymorphism in use: the service and the order call `policy.net_amount(gross, qty)` without knowing which policy it is. Python has no method overloading, so default arguments provide the "several signatures" idea (`add_item(product)` and `add_item(product, 5)`).

## Sample inputs (actual output)
From `python -m tools.run_demos`; see [evidence/B2_B4_B6_B8_demo_output.txt](evidence/B2_B4_B6_B8_demo_output.txt).

| Sample input | Expected | Actual |
|---|---|---|
| `o = Order(apex, StandardDiscount(5)); o.add_item(laptop, 2); o.add_item(mouse, 5); o.gross(), o.net(), o.priority()` | 134000.00, 127300.00, High Value | `134000.00, 127300.00, High Value` |
| `o.add_item(mouse, 1)` | ValueError: Duplicate product P002 in order | `ValueError: Duplicate product P002 in order` |
| `StandardDiscount(35)` | InvalidDiscountError: Discount must be between 0 and 30 percent. | `InvalidDiscountError: Discount must be between 0 and 30 percent.` |
| `BulkOrderDiscount().net_amount(50000, 20)` | 49000.00 | `49000.00` |
| `BulkOrderDiscount().net_amount(50000, 19)` | 50000.00 | `50000.00` |
| Loop over `[StandardDiscount(10), BulkOrderDiscount(5)]` calling `net_amount(100000, 25)` | 90000.00 and 93000.00 | `90000.00 and 93000.00` |
| `laptop.reduce_stock(50)` when stock is 40 | InsufficientStockError: Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50 | Same message |

Money is held as `Decimal`, rounded half-up to 2 places, so results print exactly as above (no float noise such as 127299.99999).

**Where the bulk policy is used:** BulkOrderDiscount was built on branch `feature/discount-policy`. Menu orders use StandardDiscount because only `discount_percent` is stored in the orders table, and the expected S8 output (53 units, 0 percent, net 3260500.00) shows no bulk extra in the menu flow.
