# 1. Requirements: QuickDeal Order Manager

## Scope
A command-line application for a small B2B seller to record customers and products, place sales orders, ship them against stock and report revenue. Data is stored in a local SQLite database. Out of scope: payments, invoices, a web UI, multi-currency (all amounts are INR) and the Sales Manager approval workflow for R7a (handled in Part A Salesforce).

## Users
| User | Role | Can do |
|---|---|---|
| Clerk (meera) | CLERK | All menu options; discount up to 10 percent; cancel Draft/Submitted orders |
| Manager (karthik) | MANAGER | Everything a Clerk can do, plus discounts above 10 percent (R7b) and cancelling Approved orders |

## Functional requirements
| ID | Requirement | Rule |
|---|---|---|
| FR1 | Users log in with username and password; 3 failed attempts end the session | B8 |
| FR2 | Add a customer (name, industry, city, unique email containing @) | B5 |
| FR3 | Add a product (unique code, name, category, unit price > 0, stock >= 0) | B5 |
| FR4 | Place an order for one customer with one or more items; a product appears once per order; the order is created as Submitted | R1, R5 |
| FR5 | Calculate gross, net (gross x (1 - discount/100), blank = 0) and priority (High Value at 100,000 or more) | R2, R4 |
| FR6 | Reject discounts outside 0 to 30 percent; a Clerk may give at most 10 percent | R3, R7b |
| FR7 | Ship an order: reduce stock for every item in one transaction; if any item lacks stock, change nothing | R6 |
| FR8 | Cancel an order with a mandatory reason; Shipped orders cannot be cancelled; only a Manager cancels an Approved order | R5, B8 |
| FR9 | View an order with its items and amounts | B5 |
| FR10 | Reports: total net value, order count and High Value / Standard split, excluding cancelled orders | R8 |
| FR11 | Search customers by part of the name (case-insensitive) | B5 |
| FR12 | Export the report summary to report.json | B9 |

## Non-functional requirements
| Area | Requirement |
|---|---|
| Reliability | Shipping is atomic (BEGIN / COMMIT / ROLLBACK). Constraints (PK, FK, UNIQUE, CHECK) protect data even if the application has a bug. Every expected error is caught and shown as a friendly message; details go to app.log. |
| Security | Passwords stored only as salted PBKDF2-SHA256 hashes (600,000 iterations). Every SQL statement is parameterised. Role-based access control for discounts and cancellations. No credentials in Git. |
| Performance | Each menu action finishes in under 1 second on the sample data. Reports load all orders with two queries (no query per order for items). Index idx_orders_customer supports customer lookups. |
| Usability | Every input is validated in a loop with a clear message (for example a quantity of `abc` asks again). |
| Maintainability | Three tiers (menu / service + models / repository) and 29 automated tests. |
