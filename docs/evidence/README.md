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

## Not yet captured
- **Live CLI run of S1 to S11** (`B5_S1_...` to `B5_S11_...`), plus `samples/app.log` and `samples/report.json`.
  - Blocked: `--init` cannot read `schema.sql` on this laptop. This is an IT-managed rule and was deliberately not bypassed.
  - The same steps pass through the real menu in the integration test IT01.
  - To produce them, follow `docs/13_s1_s11_runbook.md` after an IT exception, or in GitHub Codespaces.
