# 8. Transactions, Error Handling and Logging (B6)

## How Ship Order uses one transaction (R6)
`QuickDealService.ship_order` runs `BEGIN IMMEDIATE`, loads the order, then reduces and writes the stock for each item in item order. When every item succeeds it sets the status to Shipped and runs `COMMIT`. If any step raises, it runs `ROLLBACK`, logs ERROR plus "Transaction rolled back", and re-raises so the menu can show a friendly message. Connections use `isolation_level=None`, so BEGIN / COMMIT / ROLLBACK are explicit TCL statements.

## ACID with QuickDeal examples
- **Atomicity:** shipping order 1008 updates P003 and then fails on P001. ROLLBACK undoes the P003 update too, so either every item's stock changes or none does.
- **Consistency:** CHECK, UNIQUE and FOREIGN KEY constraints (stock >= 0, discount 0 to 30, one product per order, order needs an existing customer) mean no transaction can leave the database in an invalid state.
- **Isolation:** `BEGIN IMMEDIATE` takes the write lock before reading stock, so two clerks shipping orders for the same product at once cannot both read 40 laptops and both deduct.
- **Durability:** after COMMIT, the shipped status and new stock are in the database file and survive closing the app or a power cut (SQLite journal).

## Sample inputs (actual output)
From `python -m tools.run_demos`; see [evidence/B2_B4_B6_B8_demo_output.txt](evidence/B2_B4_B6_B8_demo_output.txt) and [evidence/demo_app.log](evidence/demo_app.log).

| # | Sample input | Expected | Actual |
|---|---|---|---|
| 1 | S9: ship order 1008 (P003 x 3, P001 x 50) | P003 reduced inside the transaction, then P001 fails; after rollback P003 = 110, P001 = 40 | Log: `Ship order 1008: P003 stock 110 -> 107 (pending commit)` then `ERROR ... Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50` and `INFO ... Transaction rolled back for order 1008`. After: `P003 = 110, P001 = 40, order 1008 status = Submitted` |
| 2 | Raise Accessories prices 10 percent in a transaction, show, ROLLBACK, show | Inside 880.00, 3850.00, 8250.00, 2750.00; after 800.00, 3500.00, 7500.00, 2500.00 | Inside: `Wireless Mouse 880.00, Mechanical Keyboard 3850.00, USB-C Dock 8250.00, HD Webcam 2750.00`; after ROLLBACK: `800.00, 3500.00, 7500.00, 2500.00` |
| 3 | Delete customer 1 (has orders) | Not deleted; "Customer has orders and cannot be deleted."; FK error in log | `RecordInUseError: Customer has orders and cannot be deleted.`; customer 1 still present; log `ERROR | Delete customer 1 failed: FOREIGN KEY constraint failed` |
| 4 | Add Apex Trading with accounts@apex.example | "A customer with this email already exists." No row added | `DuplicateRecordError: A customer with this email already exists. No row is added.`; customers still 4 |
| 5 | Ship order 1002 a second time | OrderStateError: Order 1002 is already Shipped. | `OrderStateError: Order 1002 is already Shipped.` (the menu prints `[ERROR] OrderStateError: Order 1002 is already Shipped.`) |

## Error handling
- Expected business errors are subclasses of `QuickDealError` and are caught in the menu with a friendly message. Database errors (`sqlite3.Error`) are caught as a safety net, logged with details, and shown as a short message.
- **Runtime vs compile-time errors:** Python reports syntax errors when a module is compiled to bytecode, before it runs. Errors such as `InsufficientStockError`, `IntegrityError` or a `TypeError` only appear while the code runs, so they are handled with try/except and found by tests.

## app.log
Format `YYYY-MM-DD HH:MM:SS | LEVEL | message`, with levels INFO, WARN and ERROR (`logging.addLevelName(WARNING, "WARN")`). A sample from a real S1 to S11 run is in [../samples/app.log](../samples/app.log). Passwords are never logged.
