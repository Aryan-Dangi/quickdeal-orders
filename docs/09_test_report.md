# 9. Test Report (B7)

- Framework: `unittest`. Every database test uses a fresh `:memory:` database seeded with Section 2 data.
- Command: `python -m unittest -v` (from the project folder)
- Run on 2026-12-18 with Python 3.15.2 and SQLite 3.53.4: **29 tests, 29 passed, 0 failed** (0.79 s)
- Re-run on 2026-12-21 inside the project virtual environment (`.venv\Scripts\python.exe -m unittest -v`, Python 3.15.2): **29/29 passed** (1.1 s). Output: `docs/evidence/B7_unittest_output_venv_2026-12-21.txt`; screenshot: `docs/evidence/screenshots/B7_Unit_Integration_Tests.png`.
- **Live CLI run of S1 to S11 (2026-12-22, GitHub Codespace, Python 3.14.2):** every step gave the expected output from the brief.
  - Final stock: P001 40, P002 190, P003 110. Orders: 1002 Shipped, 1007 Cancelled, 1008 Submitted.
  - `report.json` is valid and matches.
  - 29/29 tests also pass in the Codespace.
  - Evidence: `samples/`, `docs/evidence/screenshots/B5_*.png`, `B9_Report_JSON_Valid.png`.
- Raw output: [evidence/B7_unittest_output.txt](evidence/B7_unittest_output.txt)

## Required test cases
| Test ID | Scenario | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| TC01 | Standard discount | Gross 134,000, 5 percent | 127300.00 | 127300.00 | Pass |
| TC02 | Bulk discount applies | 50,000 with quantity 20 | 49000.00 | 49000.00 | Pass |
| TC03 | Bulk discount does not apply | 50,000 with quantity 19 | 50000.00 | 50000.00 | Pass |
| TC04 | Invalid discount | 35 percent (also -1, "abc", "nan") | InvalidDiscountError | InvalidDiscountError: Discount must be between 0 and 30 percent. | Pass |
| TC05 | Reduce stock | Stock 120, reduce 10 | 110 | 110 | Pass |
| TC06 | Insufficient stock | Stock 40, reduce 50 | InsufficientStockError, stock stays 40 | InsufficientStockError (Available: 40, Requested: 50); stock 40 | Pass |
| TC07 | Duplicate item in order | Add P002 twice | ValueError: Duplicate product P002 in order | ValueError: Duplicate product P002 in order | Pass |
| TC08 | Rollback on failed shipping | Order with P003 x 3 and P001 x 50, then ship | P003 stays at its original stock | P003 120, P001 40, order still Submitted | Pass |
| TC09 | Foreign key protects customer | Delete customer 1 | Delete rejected, customer still present | RecordInUseError "Customer has orders and cannot be deleted."; customer 1 present | Pass |
| TC10 | Priority label | Net 99,999.99 and 100,000.00 | Standard and High Value | Standard and High Value | Pass |

## Additional tests
| Test ID | Scenario | Input | Expected | Actual | Result |
|---|---|---|---|---|---|
| TC11 | Polymorphism | `[StandardDiscount(10), BulkOrderDiscount(5)]`, `net_amount(100000, 25)` | 90000.00, 93000.00 | 90000.00, 93000.00 | Pass |
| TC12 | Bulk validates percent | `BulkOrderDiscount(31)` | InvalidDiscountError | InvalidDiscountError | Pass |
| TC13 | Blank discount counts as 0 (R2) | `None`, `""` | 0 percent, net 43000.00 | 0, 43000.00 | Pass |
| TC14 | Encapsulation | `laptop.stock = 999` | AttributeError (read-only) | AttributeError | Pass |
| TC15 | Constructor validation | Price -5; email without @ | ValueError | ValueError | Pass |
| TC16 | B4 sample order | Laptop x 2 + Mouse x 5, 5 percent | 134000.00, 127300.00, High Value | Same | Pass |
| TC17 | Quantity must be positive | `add_item(laptop, 0)` | ValueError | ValueError | Pass |
| TC18 | Control totals | Seeded DB | 6 orders, 11 items, 66 units, gross 484500 | Same | Pass |
| TC19 | Five B2 constraints | 5 invalid INSERTs | CHECK / UNIQUE / FK messages | Same messages | Pass |
| TC20 | Duplicate email | Apex Trading, accounts@apex.example | DuplicateRecordError; still 4 customers | Same | Pass |
| TC21 | Ship then ship again | Order 1002 twice | P003 120 -> 110, P002 200 -> 190; then "Order 1002 is already Shipped." | Same | Pass |
| TC22 | Place order S4 | Customer 2, P003 x 3, P002 x 4, 5 percent | 1007, 13700.00, 13015.00, Standard, Submitted | Same | Pass |
| TC23 | RBAC discount | CLERK 20 percent, then MANAGER 20 percent | Denied with no order created; then order 1007 created | Same | Pass |
| TC24 | Cancel rules | Shipped order; blank reason; Approved order as CLERK then MANAGER | OrderStateError; ValueError; AccessDeniedError; Cancelled | Same | Pass |
| TC25 | Report S3 | Seeded DB | 403550.00, 5 orders, High Value 2, Standard 3 | Same | Pass |
| TC26 | SQL injection | `' OR '1'='1`, `nov`, `%` | [], [Nova Healthcare], [] | Same | Pass |
| TC27 | Salted hashes | Same password for meera and karthik | Different PBKDF2 hashes over 100 chars; login works; wrong password fails | Same | Pass |
| TC28 | Locked seeded users | Login before a password is set | Rejected | Rejected | Pass |
| IT01 | Integration: scenario S1 to S11 through the real menu | Steps S1 to S11 (scripted input) | All expected messages in order; final stock P001 40, P002 190, P003 110; 1002 Shipped, 1007 Cancelled, 1008 Submitted; report.json 6 orders, 3664050.00, Apex 3387800.00 | Same | Pass |

## Test types
- **Unit tests** check one class or rule in isolation (TC01 to TC07, TC10 to TC17).
- **Integration tests** check the tiers working together against a real (in-memory) SQLite database (TC08, TC09, TC18 to TC28, IT01).
- A **test case** is one input with its expected result. A **test scenario** is a user journey made of several steps (S1 to S11).
