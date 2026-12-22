# Samples

Output from the real S1 to S11 run on 2026-12-22, copied unchanged:

- `app.log`: the app's log for fresh `--init` + S1 to S11 (INFO / WARN / ERROR). No passwords are logged.
- `report.json`: written by menu option 9 at S11. Valid JSON: `orders_counted` 6, `total_net_value` 3664050.0, `by_priority` High Value 3 / Standard 3, top customers Apex Solutions 3387800.0, Nova Healthcare 114750.0, BrightEdge Retail 85500.0.

The run was done in a GitHub Codespace, because the development laptop blocks Python from reading `.sql` files. Screenshots of every step are in `docs/evidence/screenshots/B5_*.png`. To repeat it, follow `docs/13_s1_s11_runbook.md`.
