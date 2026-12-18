# 12. Version Control, JSON Export and REST (B9)

## Git
- Repository `quickdeal-orders` with a `.gitignore` for `app.log`, `*.db` and `__pycache__/`.
- The bulk discount was developed on branch `feature/discount-policy` and merged into `main` with `git merge --no-ff`, so the merge is visible in `git log --graph --oneline`.
- History: one commit per layer (schema, models, repository, service, menu, tests, feature merge, B3 queries, docs, samples).

## report.json (menu option 9)
After scenario step S10 the summary counts the 6 non-cancelled orders (1001, 1002, 1003, 1005, 1006, 1008; 1004 and 1007 are cancelled). The sample from a real run is [../samples/report.json](../samples/report.json). Expected shape:

```json
{
  "generated_on": "2026-12-01",
  "orders_counted": 6,
  "total_net_value": 3664050.00,
  "by_priority": {"High Value": 3, "Standard": 3},
  "top_customers": [
    {"customer": "Apex Solutions", "net_value": 3387800.00},
    {"customer": "Nova Healthcare", "net_value": 114750.00},
    {"customer": "BrightEdge Retail", "net_value": 85500.00}
  ]
}
```
`generated_on` is the run date. Money values are written with 2 decimals by `service.to_json`, because `json.dumps` would write `3664050.0`. The integration test re-reads the file with `json.load` and checks every value.

## REST API design for orders
| Operation | HTTP method | Example URL | Typical success code |
|---|---|---|---|
| Create an order | POST | /orders | 201 Created |
| Read one order | GET | /orders/1001 | 200 OK |
| Update order status | PUT | /orders/1001 | 200 OK |
| Delete a draft order | DELETE | /orders/1001 | 204 No Content |

Matching error codes: 400 Bad Request (invalid discount), 401/403 (not logged in / CLERK above 10 percent), 404 Not Found, 409 Conflict (order already Shipped). PATCH /orders/1001 would also suit a partial status change.

## REST with JSON vs SOAP with XML
1. REST is an architectural style: resources are URLs, and the standard HTTP methods (GET, POST, PUT, DELETE) and status codes carry the meaning. Payloads are usually light JSON, as in report.json.
2. SOAP is a protocol: every call is a POST of an XML envelope (header + body) to one endpoint, described by a WSDL contract, with errors returned as SOAP faults.
3. REST/JSON is simpler, smaller and easy to cache, and suits web and mobile clients. SOAP/XML is more verbose but gives strict contracts and built-in standards (WS-Security, transactions), which some enterprise systems still require.
