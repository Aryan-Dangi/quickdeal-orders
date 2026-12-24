# QuickDeal Order Manager

A Python + SQLite command-line application for the QuickDeal Sales Order & Inventory assessment (Part B). It handles customers, products, orders, all-or-nothing shipping against stock, role-based discounts, reports and JSON export. All data is synthetic.

## Project structure
| Path | Purpose |
|---|---|
| `schema.sql`, `seed.sql` | Table definitions (3NF, constraints) and Section 2 sample data plus users |
| `models.py` | Product, Customer, OrderItem, Order, User, DiscountPolicy / StandardDiscount / BulkOrderDiscount, custom exceptions |
| `security.py` | Salted PBKDF2 password hashing |
| `repository.py` | Repository interface and SQLite implementations (parameterised SQL), connection and transaction helpers |
| `service.py` | Business operations: place / ship / cancel orders, RBAC, reports, JSON export, logging |
| `main.py` | Login and menu (presentation tier) and command-line options |
| `tests/test_quickdeal.py` | 29 unittest tests on `:memory:` including the S1 to S11 integration test |
| `sql/b3_queries.sql`, `tools/` | B3 queries and the scripts that produce the evidence in `docs/evidence/` |
| `docs/` | Requirements, ER diagram, architecture, SDLC, normalisation, SQL, OOP, ACID, test report, debugging log, security, REST, S1 to S11 runbook |
| `docs/evidence/` | Captured outputs and terminal screenshots (index in `docs/evidence/README.md`) |
| `samples/` | `app.log` and `report.json` from a scenario S1 to S11 run |

## Setup
Requirements: Python 3.10 or newer (built and tested on 3.15.2). No third-party packages are needed.

```bash
git clone <repository-url> quickdeal-orders
cd quickdeal-orders
python --version            # on Windows you can use: py --version
```

### Virtual environment (recommended)
The app uses only the standard library, so there is nothing to install; the venv just pins the interpreter.
```bash
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1      (or call .venv\Scripts\python.exe directly)
# macOS / Linux:       source .venv/bin/activate
python -c "import sys, sqlite3; print(sys.executable, sqlite3.sqlite_version)"
```
`.venv/` is git-ignored. `requirements.txt` is not needed: there are no third-party packages.

## Create the database and set passwords
```bash
python main.py --init
```
This creates `quickdeal.db` from `schema.sql` + `seed.sql`, then asks for a password for **meera** (CLERK) and **karthik** (MANAGER). Each is typed twice, hidden, and must be at least 8 characters. Running `--init` again asks before rebuilding the database.

### How a password is set
- `seed.sql` creates both users **locked** (`password_hash = '!'`, which is not a valid hash), so no password is ever stored in Git.
- The password you type is hashed by `security.hash_password`: PBKDF2-HMAC-SHA256, 600,000 iterations, with a new random 16-byte salt.
- The users table stores only `pbkdf2_sha256$<iterations>$<salt>$<hash>`. Login recomputes the hash with the stored salt and compares in constant time.
- To change a password later: `python main.py --set-password meera`

## Run
```bash
python main.py
```
Log in as meera or karthik, then choose from the menu: 1 Add customer, 2 Add product, 3 Place order, 4 Ship order, 5 Cancel order, 6 View order, 7 Reports, 8 Search customer, 9 Export report (JSON), 0 Exit.

- Log lines (INFO / WARN / ERROR) go to `app.log`.
- Option 9 writes `report.json`.
- Both files, and `quickdeal.db`, are created in the project folder; `app.log` and the database are git-ignored.

To repeat acceptance scenario S1 to S11, start from a fresh database (`python main.py --init`, answer `yes`) and follow the steps in the assessment brief.

## Test
```bash
python -m unittest -v
```
This runs 29 tests: unit tests TC01 to TC10 and more, plus the S1 to S11 integration test, each on a fresh in-memory database.

Evidence scripts (fresh in-memory database each time):
```bash
python -m tools.b3_run_queries   # B3 Q1-Q8, view, query plans before/after the index
python -m tools.run_demos        # B2 constraint tests, B4 shell samples, B6 and B8 sample inputs
```

## Business rules implemented
R1 one product per order (dict + set + UNIQUE), R2 net = gross x (1 - discount/100), R3 discount 0 to 30, R4 High Value at 100,000 or more, R5 status path plus mandatory cancel reason, R6 atomic shipping, R7b Clerk at most 10 percent, R8 cancelled orders excluded from reports. R7a (approval) is handled in Part A (Salesforce approval process).

## Troubleshooting
- **Windows: `python` fails with "Failed to import encodings module"**: use `py` instead (for example `py main.py --init`).
- **`PermissionError: [Errno 13]` on `schema.sql` during `--init`**: on the development laptop an IT-managed endpoint rule stops script-run Python (including a `.venv`) from reading any `.sql` file. `python -m unittest` and the `tools` scripts are not affected. Do not rename files or change permissions to get round it: ask IT for an exception, or run in GitHub Codespaces. The live S1 to S11 run was done in a Codespace (see `docs/evidence/README.md`).
- **"quickdeal.db has no QuickDeal tables"**: run `python main.py --init`.
