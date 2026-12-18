# 4. SDLC Table

| Phase | Activity | Artefact produced |
|---|---|---|
| Requirements | Read the assessment brief, business rules R1 to R8 and Section 2 data; identified users and scope | docs/01_requirements.md |
| Analysis | Normalised the flat order sheet (1NF, 2NF, 3NF); checked control totals (6 orders, 11 items, 66 units, gross 484,500, net 403,550) | docs/05_normalisation_and_constraints.md |
| Design | ER diagram, three-tier architecture, class design (discount policy interface, repository interface), REST design | docs/02_er_diagram.md, docs/03_architecture.md, docs/07_oop_design.md, docs/12_git_json_rest.md |
| Development | schema.sql, seed.sql, models.py, security.py, repository.py, service.py, main.py; bulk discount on branch feature/discount-policy, merged into main | Source code and Git history (`git log --graph`) |
| Testing | 29 unittest tests on `:memory:` including integration test S1 to S11; SQL query and constraint checks; debugging | tests/test_quickdeal.py, docs/09_test_report.md, docs/10_debugging_log.md, docs/evidence/ |
| Deployment | Setup and run steps; database created with `python main.py --init`; passwords set at setup time (never in Git) | README.md, .gitignore |
| Maintenance | Logging to app.log (INFO / WARN / ERROR) for support; tests rerun before every change; Repository interface allows a database change | app.log (sample in samples/), README.md |
