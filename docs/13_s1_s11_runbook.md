# Acceptance scenario S1 to S11: runbook

Use this to run the live CLI demo and capture its evidence. The inputs and expected outputs are taken from the assessment brief.

> **Done on 2026-12-22** in a GitHub Codespace. All steps matched the brief. Evidence: `samples/` and `docs/evidence/screenshots/B5_*.png`. The screenshot names in the table below were the plan; the final files combine two steps per screen (see `docs/evidence/README.md`).

## 1. Where to run it

On the development laptop, `--init` fails with `PermissionError [Errno 13]` on `schema.sql`. An IT-managed endpoint rule blocks script-run Python from reading `.sql` files (see `10_debugging_log.md` and `evidence/screenshots/B5_Init_PermissionError.png`). Use one of these:

- **A. IT exception (preferred).** Ask IT to allow `python.exe` (Python 3.15, including `C:\SalesforceProjects\quickdeal-orders\.venv`) to read `.sql` files in this folder. The ticket text is in `PART_B_SUMMARY.md` §5.
- **B. GitHub Codespaces.** Push the repo to GitHub, then open it in Codespaces: **Code > Codespaces > Create codespace on main**. In the Codespace terminal run `python3 -m venv .venv && source .venv/bin/activate`. Then follow the same steps, using `python` instead of `.venv\Scripts\python.exe`.

## 2. Fresh database

```powershell
.venv\Scripts\python.exe main.py --init      # answer "yes" if asked to rebuild; set passwords for meera and karthik (hidden input)
Remove-Item app.log -ErrorAction SilentlyContinue   # optional: start app.log clean for the sample
.venv\Scripts\python.exe main.py
```

Only `quickdeal.db` and `app.log` change; both are git-ignored. Never show or type the real passwords where they could be captured: the password prompt hides input.

## 3. Steps, inputs and expected output

| Step | Input | Expected output | Screenshot |
|---|---|---|---|
| S1 | meera / `wrong123` | `Invalid username or password. (Attempt 1 of 3)` | B5_S1_Invalid_Login.png |
| S2 | meera / her password | `Welcome, meera (CLERK)` + menu | B5_S2_Clerk_Login.png |
| S3 | 7 | `Total net value (excl. cancelled): 403550.00`, `Orders counted: 5`, `High Value: 2 \| Standard: 3` | B5_S3_Initial_Report.png |
| S4 | 3; customer 2; P003 x 3; P002 x 4; blank; discount 5 | `Order 1007 created for BrightEdge Retail`, `Gross 13700.00 \| Discount 5.00%`, `Net 13015.00 \| Standard \| Submitted` | B5_S4_Order_Creation.png |
| S5 | 3; customer 1; P001 x 1; blank; discount 20 | `[DENIED] Discounts above 10% need a MANAGER login. Order not created.` | B5_S5_Clerk_Discount_Restriction.png |
| S6 | 8; `nov` | `3 \| Nova Healthcare \| Healthcare \| Coimbatore` | B5_S6_Customer_Search.png |
| S7 | 4; order 1002 | `Order 1002 shipped.` `P003: 120 -> 110`, `P002: 200 -> 190` | B5_S7_Successful_Shipping.png |
| S8 | 3; customer 1; P003 x 3; P001 x 50; blank; discount 0 | `Order 1008 created for Apex Solutions`, `Gross 3260500.00 \| Discount 0.00%`, `Net 3260500.00 \| High Value \| Submitted` | B5_S8_S9_Stock_Rollback.png |
| S9 | 4; order 1008 | `[ERROR] Insufficient stock for Laptop Pro 14. Available: 40, Requested: 50`, `Transaction rolled back.`, `Order 1008 remains Submitted.`, `Stock unchanged: P003 = 110, P001 = 40` | (same shot as S8) |
| S10 | 5; order 1007; blank reason; then `Customer changed requirements` | `A cancellation reason is required.` then `Order 1007 cancelled.` | B5_S10_Order_Cancellation.png |
| S11 | 9 | `report.json written.` | B5_S11_JSON_Export.png |
| M1 (extra, after S11) | 0 Exit; log in as karthik; 3; customer 1; P002 x 1; blank; discount 20 | Order created (MANAGER may give up to 30%) | B5_M1_Manager_Discount_Allowed.png |

Run M1 only after the samples below are copied, so they stay exactly as S1 to S11 produced them.

## 4. Save the samples

```powershell
Copy-Item app.log samples\app.log
Copy-Item report.json samples\report.json
.venv\Scripts\python.exe -c "import json; d=json.load(open('samples/report.json')); print('valid JSON', list(d)[:6])"
```

Expected `report.json` content (asserted by IT01):
- `orders_counted` 6 (Cancelled excluded)
- `total_net_value` 3664050.00
- `by_priority` High Value 3, Standard 3
- `top_customers`: Apex Solutions 3387800.00, Nova Healthcare 114750.00, BrightEdge Retail 85500.00
- final stock: P001 40, P002 190, P003 110
- 1002 Shipped, 1007 Cancelled, 1008 Submitted

## 5. Commit

```powershell
git add samples/app.log samples/report.json docs/evidence/screenshots/B5_*.png
git commit -m "Live S1-S11 run: samples and screenshots"
```
