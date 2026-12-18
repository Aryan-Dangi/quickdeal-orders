# 3. Three-Tier Architecture and Technology Note

```mermaid
flowchart TB
    U([Clerk / Manager]) --> P
    subgraph P[Presentation tier]
        M["main.py<br/>QuickDealApp: login, menu 0-9,<br/>input validation loops, messages"]
    end
    subgraph B[Business-logic tier]
        S["service.py<br/>QuickDealService: place / ship / cancel,<br/>RBAC, transactions, reports, JSON export, logging"]
        MO["models.py<br/>Product, Customer, OrderItem, Order, User,<br/>DiscountPolicy -> StandardDiscount -> BulkOrderDiscount,<br/>custom exceptions"]
        SEC["security.py<br/>PBKDF2 hash / verify"]
    end
    subgraph D[Data-access tier]
        R["repository.py<br/>Repository interface + SqliteCustomer/Product/Order/UserRepository<br/>(parameterised SQL only)"]
    end
    DB[(SQLite: quickdeal.db<br/>schema.sql + seed.sql)]
    P --> B
    S --> MO
    S --> SEC
    B --> D
    D --> DB
    S -. INFO / WARN / ERROR .-> L[[app.log]]
```

```
+-----------------------------+
| Presentation   main.py      |  menu, prompts, friendly messages
+-------------+---------------+
              v
+-----------------------------+
| Business logic              |  service.py (use cases, RBAC, transactions)
|                             |  models.py  (entities, discount policies, exceptions)
+-------------+---------------+
              v
+-----------------------------+
| Data access  repository.py  |  Repository interface + SQLite implementations
+-------------+---------------+
              v
+-----------------------------+
| Database     SQLite file    |  tables, constraints, FK enforcement
+-----------------------------+
```

Each tier calls only the tier below it. The menu never runs SQL, and the repository never prints. This means the same service can be tested without the menu (unit tests), and SQLite could be replaced by another database by writing a new Repository implementation.

**Client-server note:** SQLite is an embedded database, a library inside the application process. With MySQL or PostgreSQL the database tier would be a separate server reached over the network: the classic client-server model. Only repository.py would change.

## Technology note
1. **Why Python:** it has SQLite (`sqlite3`), hashing (`hashlib`), JSON, logging and `unittest` in the standard library, so the app needs no third-party packages, and its readable OOP suits a training project.
2. **Compiled vs interpreted:** compiled languages (C, Go) are translated to machine code before running, so they run fast and catch type errors at build time. Python is interpreted: it is compiled to bytecode and run by the Python virtual machine at run time.
3. **Consequence:** in Python, many errors (wrong attribute, wrong type) appear only when that line runs. That is why the project relies on automated tests.
4. **Frontend:** the presentation tier `main.py` (text menu in the console) is the frontend.
5. **Backend:** `service.py`, `models.py` and `repository.py`, plus the SQLite database, form the backend. They run in the same process, but would move to a server unchanged if a REST API (see docs/12) replaced the menu.
