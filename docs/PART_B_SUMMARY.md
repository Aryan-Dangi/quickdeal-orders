# QuickDeal Part B: Full Status Report (context handover)

> Paste this whole file into a new Claude session to restore context.
> Last updated: 2026-12-21. Source of truth: `QuickDeal_Mini_Project_Assessment.pdf`, Part B (B1 to B9, 50 marks).
> Combined A+B status and tracking files: `C:\SalesforceProjects\QuickDeal\submission\` (FINAL_SUBMISSION_REPORT.md). Re-checked 2026-12-21: 29/29 tests pass; `--init` still blocked; Part B stays Python + SQLite (no Java/MySQL code exists).

---

## 1. Snapshot

| Item | State |
|---|---|
| Repo | `C:\SalesforceProjects\quickdeal-orders`: local git, branch `main`, **not pushed to GitHub yet** |
| Stack | Python 3.15.2 (run with `py`, not `python`) and SQLite 3.53.4. Standard library only, no pip installs |
| Code | Done: all of B1 to B9 is implemented |
| Unit tests | **29/29 pass** (`py -m unittest -v`, about 1 s), including the full S1 to S11 integration test |
| Evidence | Real outputs saved in `docs/evidence/` |
| Blocker | `py main.py --init` fails on this laptop with `PermissionError [Errno 13]` reading `schema.sql` (endpoint security, see section 5). It also fails inside the `.venv` |
| 2026-12-21 update | `.venv` created. 29/29 tests pass in it. 9 terminal screenshots (B2, B3 x4, B5 init failure, B6, B7, B8) are in `docs/evidence/screenshots/`. The live S1–S11 runbook is `docs/13_s1_s11_runbook.md`; the live run waits on an IT exception or Codespaces |
| Deliverables | **Live S1–S11 run done on 2026-12-22 in a GitHub Codespace**: `samples/app.log`, `samples/report.json` (validated) and B5 screenshots. Private repo: https://github.com/Aryan-Dangi/quickdeal-orders |
| Part A | Separate project `C:\SalesforceProjects\QuickDeal` (SFDX, org alias `QuickDeal`), summarised in `docs/PART_A_SUMMARY.txt` there |

---

## 2. Rules that still apply (from the original brief)

- The PDF is the single source of truth. Do not fabricate outputs, tests, commits, screenshots or evidence.
- No credentials, passwords or tokens in files, logs or commits. Demo passwords are typed at runtime only.
- Do not claim Copado or Agentforce were used unless they really were.
- Part A org: never reset it, never delete assessment records, and keep the A1/A2 naming (`Order_Reference__c`, `Stock_Quantity__c`). Leave `Student__c`, `Course__c`, `Batch__c` and `Enrollment__c` alone. No destructive deploys without approval.
- LevelShift policy: develop only in VS Code with the approved Claude extension. Synthetic data only.
- Style: short, direct, bullets.

---

## 3. File map

```
quickdeal-orders/
├─ schema.sql            3NF DDL, all constraints, AUTOINCREMENT orders from 1001
├─ seed.sql              Section 2 data (categories, customers, P001-P006, orders 1001-1006, items, users)
├─ models.py             Domain classes, DiscountPolicy ABC, Standard/Bulk discounts, exception hierarchy
├─ security.py           PBKDF2-HMAC-SHA256 (600k iterations, 16-byte salt), verify, dummy hash
├─ repository.py         connect(), create_schema(), transaction(), Repository ABC + SQLite repos
├─ service.py            QuickDealService: auth, RBAC, place/ship/cancel, reports, JSON export
├─ main.py               Menu CLI (login, options 0-9), --init / --set-password / --report / --db
├─ tests/test_quickdeal.py  29 unittest tests on :memory: (TC01-TC10 + extra + S1-S11 integration)
├─ sql/b3_queries.sql    Q1-Q8, view v_order_summary, idx_orders_customer, EXPLAIN before/after
├─ tools/b3_run_queries.py  Runs B3 SQL and writes docs/evidence/B3_query_results.txt
├─ tools/run_demos.py    Runs B2/B4/B6/B8 samples and writes docs/evidence/B2_B4_B6_B8_demo_output.txt
├─ docs/01..12_*.md      Written deliverables (see section 4)
├─ docs/evidence/        B3_query_results.txt, B2_B4_B6_B8_demo_output.txt, B7_unittest_output.txt, demo_app.log
├─ samples/README.md     How to produce samples/app.log and samples/report.json (files NOT created yet)
├─ README.md             Setup, password setup, run, test, troubleshooting
└─ .gitignore            /app.log (root only), *.db, *.db-journal, __pycache__/, *.pyc, venvs, .vscode/, .idea/
```

App runtime files: `quickdeal.db`, `app.log` and `report.json` are written to the project folder and are git-ignored. Copy them into `samples/` for submission.

---

## 4. Part B, item by item

| # | Marks | What was built | Where | Status |
|---|---|---|---|---|
| B1 | 4 | Requirements (scope, Clerk/Manager, more than 8 FRs, NFRs), ER diagram (Mermaid, cardinalities), three-tier diagram, SDLC artefact table, 5-line tech note | `docs/01_requirements.md`, `02_er_diagram.md`, `03_architecture.md`, `04_sdlc.md` | Done |
| B2 | 6 | 1NF→2NF→3NF steps; schema with every listed constraint, `PRAGMA foreign_keys=ON`; 5 constraint tests run with real messages; DDL/DML/DQL/DCL/TCL table | `schema.sql`, `docs/05_normalisation_and_constraints.md`, `docs/evidence/B2_B4_B6_B8_demo_output.txt` | Done. GRANT/REVOKE are theory only (SQLite has no DCL), as the PDF allows |
| B3 | 10 | Q1 to Q8 match the expected rows. View `v_order_summary`. Index plan before and after shows `SEARCH orders USING INDEX idx_orders_customer (customer_id=?)`. 3-line index note | `sql/b3_queries.sql`, `docs/06_sql_queries.md`, `docs/evidence/B3_query_results.txt` | Done (needed `ANALYZE` before both plans) |
| B4 | 8 | DiscountPolicy ABC, StandardDiscount, BulkOrderDiscount, Product (private `__stock` + property), Customer/OrderItem validation, Order (dict by code, `add_item(qty=1)`, gross/net/priority/`__str__`), Repository ABC + SqliteOrderRepository, exception hierarchy. All 8 sample inputs reproduce the expected output | `models.py`, `repository.py`, `docs/07_oop_design.md`, evidence file | Done |
| B5 | 6 | Login (3 attempts), menu 1-9/0, cart dict, duplicate set, lists of tuples for reports, input validation loops ("abc" asks again), Submitted on create, ship per R6, cancel needs a reason and is blocked for Shipped | `main.py`, `service.py` | Code done; S1 to S11 verified by the integration test. **Live CLI run blocked locally** |
| B6 | 6 | Ship in one `BEGIN IMMEDIATE` transaction with COMMIT or ROLLBACK; try/except with friendly messages; INFO/WARN/ERROR lines in `app.log`; ACID note; samples 1 to 5 reproduced | `service.py`, `docs/08_transactions_acid.md`, evidence + `docs/evidence/demo_app.log` | Done |
| B7 | 5 | 29 tests on `:memory:` (TC01-TC10 + more) and an integration test for S1 to S11 (final stock + statuses + report.json values); test report table; 3-entry debugging log | `tests/test_quickdeal.py`, `docs/09_test_report.md`, `docs/10_debugging_log.md`, `docs/evidence/B7_unittest_output.txt` | Done (see gap G4) |
| B8 | 3 | Parameterised SQL everywhere (LIKE escaped); PBKDF2 salted hashes; meera CLERK / karthik MANAGER seeded **locked** (`'!'`) and passwords set at `--init` or `--set-password`; RBAC (discount above 10% and cancel Approved = MANAGER only); hashing vs encryption note | `security.py`, `service.py`, `docs/11_security.md`, README | Done. Verified: injection gives "No customers found."; same password gives different hashes; clerk denied with a WARN line; manager order created |
| B9 | 2 | 13 commits; `.gitignore`; README; `feature/discount-policy` merged `--no-ff`; option 9 writes `report.json` in the B9 layout; REST table + REST vs SOAP note | git history, `service.py::export_report`, `docs/12_git_json_rest.md` | Done locally. **GitHub push pending** |

### Verified numbers (from real runs and tests)
- S3 report: total 403550.00, 5 orders, High Value 2 | Standard 3.
- S4: Order 1007 for BrightEdge, gross 13700.00, net 13015.00.
- S7: P003 120→110, P002 200→190.
- S8/S9: order 1008 net 3260500.00. Ship fails with "Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50", is rolled back, and stock stays P003=110, P001=40.
- After S11, report.json shows 6 orders, total 3664050.00, High Value 3 / Standard 3. Top customers: Apex 3387800.00, Nova 114750.00, BrightEdge 85500.00.
- B6 sample 2: inside the transaction 880.00 / 3850.00 / 8250.00 / 2750.00; after rollback 800.00 / 3500.00 / 7500.00 / 2500.00.

### Git history (main)
```
982b04f README   b34d4e3 docs   93d426c B3
ba6fbde Merge feature/discount-policy (--no-ff)   561d77a BulkOrderDiscount (on branch)
245a375 tests   105328d menu CLI   f725c1f service   55b043c repository
dc374c8 models/security   90f3242 schema/seed   d9f24a8 scaffold
```
Commit trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`

---

## 5. What is NOT working, and why

**Symptom**
```
PS C:\SalesforceProjects\quickdeal-orders> py main.py --init
[ERROR] Could not create the database: [Errno 13] Permission denied: '...\\schema.sql'
```

**Facts established**
- It fails only when Python is started with a script file: `py main.py`, `py -m main`, or the direct `python.exe`.
- The same read works under `py -m unittest`, `py -m tools.*`, `py -c` and `py - < file`.
- `.py` files in the folder read fine. Only the `.sql` reads (`schema.sql`, `seed.sql`) are denied.
- It is not a code bug: the 29 tests exercise the same `create_schema()` on `:memory:`.
- `schema.sql` has no Zone.Identifier mark (it is not flagged as downloaded). No Defender events were found.
- The laptop runs **Kaspersky Endpoint Security 21.17**, centrally managed by IT through `klnagent`, plus SonicWall Client Protection.

- Re-test on 2026-12-21: script-run python is denied on **any** `.sql` file in **any** folder, while a `.txt` copy of the same content reads fine. The ACL on `schema.sql` is normal. No Kaspersky event-log entries were found. The probe files were deleted afterwards.

**Likely cause (not yet confirmed):** an endpoint-security rule based on file extension (Kaspersky, SonicWall or another IT-managed DLP agent) blocks python.exe from reading `.sql` files when Python is started with a script. Renaming the files to `.txt` would get past it, but that is a bypass of a managed control and was deliberately not done.

**Decision:** we will not work around it locally, because that would mean bypassing a managed security control. The fix is an IT exception.

**IT ticket text**
> An endpoint-security rule (Kaspersky, SonicWall or DLP) blocks Python scripts from reading any `.sql` file, for example in `C:\SalesforceProjects\quickdeal-orders` (PermissionError Errno 13 on `py main.py --init`). This is a LevelShift trainee assessment with synthetic data only. Please allow the Python 3.15 `python.exe` to read that folder, or add a trusted exception for it.

To confirm first: Kaspersky UI → Reports → Host Intrusion Prevention or Application Control → look for a blocked entry for `python.exe` and `schema.sql`.

---

## 6. Open gaps (to-do)

| ID | Gap | Fix |
|---|---|---|
| G1 | `--init` blocked locally | IT exception (section 5) **or** run in a Codespace (section 7) |
| G2 | `samples/app.log` + `samples/report.json` not produced from a real S1 to S11 run (submission items 1 and 3) | After G1, follow `samples/README.md`, copy the files into `samples/`, then commit |
| G3 | Repo not on GitHub (B9 + submission item 1); `gh` is not installed | Create an empty GitHub repo `quickdeal-orders`, then `git remote add origin <url>` and `git push -u origin main feature/discount-policy` |
| G4 | Debugging log entry 1 (syntax error) is from Part A Apex (reserved word `on`) and the exact compiler message was not kept | Fine to explain at the demo; or replace it with a real Python syntax error if you hit one |
| G5 | Live 5-minute demo (S1 to S11 + unit tests) needs a working environment | G1 solves it; the unit tests already run locally |
| G6 | `report.json` `generated_on` will show the real run date, not 2026-12-01 | Expected; the PDF says timestamps will differ |

---

## 7. Can we fix it in GitHub Codespaces? Yes, very likely

A Codespace is a Linux container in the cloud. The laptop's Kaspersky and SonicWall policies do not run there, so `--init` should work. It is a separate approved environment, not a workaround on the laptop.

**Check first:** confirm with your trainer or IT that GitHub Codespaces is acceptable under LevelShift policy. Use it from **VS Code desktop** (GitHub Codespaces extension) with the approved Claude extension, not the browser or claude.ai. The data is synthetic and there are no secrets in the repo.

**Compatibility:** stdlib only, and no syntax newer than Python 3.10 was found, so it should run on the Codespace default Python 3.12. This has **not been tested** on anything except 3.15.

**Steps**
1. Push the repo (G3).
2. On GitHub: repo → **Code → Codespaces → Create codespace on main**, then open it in VS Code desktop.
3. In the Codespace terminal (use `python3`, not `py`):
   ```bash
   python3 --version
   python3 -m unittest -v          # expect: Ran 29 tests ... OK
   python3 main.py --init          # type passwords for meera and karthik when asked (hidden input)
   python3 main.py                 # run S1 to S11 exactly as in the PDF
   ```
4. Save the evidence:
   ```bash
   cp app.log samples/app.log
   cp report.json samples/report.json
   git add samples/app.log samples/report.json
   git commit -m "Add sample app.log and report.json from S1-S11 run"
   git push
   ```
   `.gitignore` uses `/app.log`, so only the root log is ignored and `samples/app.log` can be committed. Run `git status` to confirm before committing.
5. Back on the laptop, run `git pull`. Stop or delete the Codespace afterwards to save free-tier hours.

**Notes**
- Never type the demo passwords into any file, commit or chat.
- Claude in a new Codespace session has no memory of this work. Paste this file to give it the context.

---

## 8. Commands cheat sheet (Windows laptop)

```powershell
cd C:\SalesforceProjects\quickdeal-orders
py -m unittest -v                     # 29 tests
py -m tools.b3_run_queries            # regenerate B3 evidence
py -m tools.run_demos                 # regenerate B2/B4/B6/B8 evidence
py main.py --init                     # BLOCKED here until the IT exception
py main.py --set-password meera       # reset a password
py main.py --report                   # print the report without the menu
```
Gotcha: on this laptop `python script.py` crashes ("Failed to import encodings module"). Always use `py`.

---

## 9. Submission checklist (Part B)

- [x] schema.sql, seed.sql, source code, tests, README
- [x] docs/: requirements, ER, architecture, SDLC, normalisation, ACID, test report, debugging log, hashing vs encryption, REST table
- [x] More than 8 meaningful commits, `.gitignore`, feature branch merged
- [ ] GitHub repo link (G3)
- [ ] Sample `app.log` from a real run (G2)
- [ ] `report.json` from S11 (G2)
- [ ] Practise the 5-minute live demo: S1 to S11 + `unittest` (G5)
