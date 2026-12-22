# Part B evidence

## Environment
- Windows 11, Python 3.15.2 (CPython, 64-bit). Standard library only.
- Project virtual environment: `.venv` (created 2026-12-21 with `py -m venv .venv`; git-ignored).
- All runs below use `.venv\Scripts\python.exe` from the repository root.

## Text outputs

| File | Command | Covers |
|---|---|---|
| B3_query_results.txt | `python -m tools.b3_run_queries` | B3 Q1 to Q8, view, query plans before and after the index |
| B2_B4_B6_B8_demo_output.txt | `python -m tools.run_demos` | B2 constraints, B4 samples, B6 samples 1 to 5, B8 checks |
| demo_app.log | written by `tools.run_demos` (last run 2026-12-21) | B6 INFO / WARN / ERROR log lines |
| B7_unittest_output.txt | `python -m unittest -v` (2026-12-18) | B7, 29/29 |
| B7_unittest_output_2026-12-21.txt / B7_unittest_output_venv_2026-12-21.txt | same, re-run (second file inside `.venv`) | B7, 29/29 |

## Screenshots (`screenshots/`)
- Captured on 2026-12-21 from real console windows (conhost + PowerShell) with the Windows `PrintWindow` API.
- Each image shows the command that produced it and its output, unedited.
- Long outputs are split with `Select-Object -First/-Skip`, and the split is visible in the command line.
- No passwords or secrets appear. The B8 shot shows PBKDF2 hashes truncated by the app, which is the evidence that salted hashes are stored.

| File | Shows |
|---|---|
| B2_B4_Constraints_and_OOP.png | 5 constraint violations with real SQLite messages; B4 OOP samples |
| B3_SQL_Q1_Q3.png, B3_SQL_Q4_Q6.png, B3_SQL_Q7_Q8_View.png | Q1 to Q8 results and the `v_order_summary` view |
| B3_Index_Query_Plans.png | Q3 plan before and after `idx_orders_customer` |
| B6_Transactions_and_Logging.png | Rollback on insufficient stock, price-update rollback, FK, duplicate, double ship; log lines |
| B7_Unit_Integration_Tests.png | `python -m unittest -v`: 29 tests, OK (includes the S1 to S11 integration test) |
| B8_Security_Checks.png | SQL injection text treated as data, salted hashes, Clerk denied / Manager allowed 20% |
| B5_Init_PermissionError.png | The real `main.py --init` failure on the development laptop (endpoint rule on `.sql` files) |
| B5_Init_Fresh_Database.png | Codespace: `.venv` interpreter, `python main.py --init` on a fresh database; passwords shown only as `********` |
| B5_S1_Invalid_Login.png | S1: `Invalid username or password. (Attempt 1 of 3)` |
| B5_S2_S3_Clerk_Login_and_Initial_Report.png | S2 `Welcome, meera (CLERK)`; S3 total net 403550.00, 5 orders, High Value 2 / Standard 3 |
| B5_S4_S5_Order_Creation_and_Clerk_Discount_Restriction.png | S4 order 1007, gross 13700.00, net 13015.00; S5 `[DENIED] Discounts above 10% need a MANAGER login.` |
| B5_S6_S7_Customer_Search_and_Successful_Shipping.png | S6 `3 \| Nova Healthcare \| Healthcare \| Coimbatore`; S7 order 1002 shipped, P003 120 -> 110, P002 200 -> 190 |
| B5_S8_S9_High_Value_Order_and_Stock_Rollback.png | S8 order 1008, net 3260500.00 High Value; S9 insufficient stock, `Transaction rolled back.`, stock unchanged P003 110 / P001 40 |
| B5_S10_S11_Order_Cancellation_and_JSON_Export.png | S10 blank reason rejected, then `Order 1007 cancelled.`; S11 `report.json written.` |
| B9_Report_JSON_Valid.png | `python -m json.tool report.json`: valid JSON; 6 orders, 3664050.0, High Value 3 / Standard 3, top customers |
| B5_Final_State_and_Tests.png | Database after S11: P001 40, P002 190, P003 110; 1002 Shipped, 1007 Cancelled, 1008 Submitted; 29 tests OK in the Codespace |
| B5_Manager_Discount_Allowed.png | Extra check after the samples were saved: karthik (MANAGER) gives 20% and order 1009 is created |

## Live CLI run (S1 to S11), 2026-12-22
- **Where:** a GitHub Codespace on the private repo (Linux, Python 3.14.2 in `.venv`, SQLite 3.45.1). The laptop rule on `.sql` files does not apply there.
- **What ran:** fresh `--init`, then one `python main.py` session running S1 to S11 in the order the brief gives.
- **How it was captured:** the session ran in a real console window on the laptop through `gh codespace ssh`. A feeder typed each step's inputs, the app echoed them, and the window was captured after each step.
- **Passwords:** generated at random in the Codespace and kept in a private file there (mode 600, deleted afterwards). They appear only as `********`.
- **Samples:** `samples/app.log` and `samples/report.json` were copied from that run unchanged. `report.json` was validated: 6 orders, 3664050.0, by_priority 3/3, Apex Solutions 3387800.0.
- **Screenshot naming:** where one screen shows two steps, a single screenshot covers both (for example S4_S5), so there are no duplicate images.
