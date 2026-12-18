# 11. Database and Application Security (B8)

## Controls in the code
| Control | Where |
|---|---|
| Parameterised queries (`?` placeholders) for every statement; no string concatenation with user input | repository.py; tools scripts |
| LIKE wildcards in search text (`%`, `_`) escaped, so they match literally | `SqliteCustomerRepository.search` |
| Salted PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte random salt per password; constant-time compare | security.py |
| Seeded users are locked (`password_hash = '!'`) until a password is set at setup; no password is stored in Git | seed.sql, `main.py --init` / `--set-password` |
| Same response and similar timing for an unknown username and a wrong password (dummy hash check) | `QuickDealService.authenticate` |
| 3 login attempts, then exit | `QuickDealApp.login` |
| RBAC: discount above 10 percent and cancelling an Approved order need MANAGER | `QuickDealService.place_order`, `Order.ensure_can_cancel` |
| Passwords never printed or logged; hidden input with `getpass` at the console | main.py, service.py |

## Hashing vs encryption
1. **Hashing** is one-way: a password cannot be recovered from its hash. You check a password by hashing the attempt with the same salt and comparing, and the salt makes equal passwords produce different hashes.
2. **Encryption** is two-way: data is scrambled with a key and can be decrypted by anyone holding the key. It is for data you must read back later.
3. **In QuickDeal:** hashing (PBKDF2) for user passwords in the users table. Encryption would belong to data we need back, such as customer emails or the database file at rest (for example SQLCipher or disk encryption), backups, and HTTPS/TLS if the REST API were built.

## Sample inputs (actual output)
From `python -m tools.run_demos` ([evidence/B2_B4_B6_B8_demo_output.txt](evidence/B2_B4_B6_B8_demo_output.txt)) and the tests.

| Sample input | Expected | Actual |
|---|---|---|
| Search customer text `' OR '1'='1` | No customers found (text treated as plain data) | `No customers found.` (also `test_sql_injection_text_is_plain_data`) |
| Open the users table | Long hash string; same password for two users gives two different hashes | After setting the same demo password for both: `pbkdf2_sha256$600000$9867944910ef...` and `pbkdf2_sha256$600000$2215be41fd2f...`, 118 characters each, different salts and hashes |
| Clerk gives a 20 percent discount (S5) | [DENIED] message and a WARN line in app.log | `AccessDeniedError: Discounts above 10% need a MANAGER login. Order not created.`; log `WARN | Discount 20.00% denied for role CLERK` |
| Karthik (MANAGER) gives 20 percent for customer 1 | Order is created | `Order 1007 | Apex Solutions | Submitted | Gross 65000.00 | Discount 20.00% | Net 52000.00 | Standard` |

The demo password was used only in an in-memory database and is not stored anywhere.
