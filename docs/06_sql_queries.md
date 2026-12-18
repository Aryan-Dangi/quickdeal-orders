# 6. SQL Queries, Joins, Aggregates, Views and Indexes (B3)

- SQL: [../sql/b3_queries.sql](../sql/b3_queries.sql)
- Runner: `python -m tools.b3_run_queries` (fresh in-memory database seeded from schema.sql + seed.sql)
- Full actual output, including the SQL first lines: [evidence/B3_query_results.txt](evidence/B3_query_results.txt)

Net amount for an order = sum of line totals x (1 - discount / 100). Amounts are formatted with `printf('%.2f', ...)`.

| Query | Technique | Expected | Actual |
|---|---|---|---|
| Q1 | JOIN, WHERE, GROUP BY, ORDER BY | 1001 127300.00, 1003 114750.00, 1005 76000.00, 1002 43000.00, 1006 42500.00 | Same 5 rows, same order |
| Q2 | DISTINCT | Education, Healthcare, IT Services, Retail | Same (4 rows) |
| Q3 | GROUP BY, HAVING | Apex 1 127300.00, Nova 1 114750.00, BrightEdge 2 85500.00 | Same (3 rows) |
| Q4 | JOIN, SUM, ORDER BY, LIMIT | Wireless Mouse 15, Mechanical Keyboard 14, Monitor 27 inch 7 | Same (Monitor 27 inch beats USB-C Dock, also 7, on the name tie-break) |
| Q5 | Subquery (NOT IN) | HD Webcam (P006) | P006, HD Webcam (1 row) |
| Q6 | COUNT, AVG, MIN, MAX, SUM | Accessories 4 3575.00 800.00 7500.00 490; Computers 1 65000.00 ... 40; Displays 1 18000.00 ... 60 | Same (3 rows) |
| Q7 | INSERT, LEFT JOIN, DELETE | Apex 2, BrightEdge 2, Nova 1, Orion 1, Zenith 0; DELETE affects 1 row | Same; `1 row affected` |
| Q8 | View + index | 1001 Apex 134000.00 5.0 127300.00 High Value; 1003 Nova 127500.00 10.0 114750.00 High Value | Same (2 rows) |

## Q8: query plan for Q3, before and after `idx_orders_customer` (actual)
```
BEFORE                                         AFTER CREATE INDEX idx_orders_customer ON orders (customer_id)
SCAN i                                         SCAN c
BLOOM FILTER ON o (order_id=?)                 SEARCH o USING INDEX idx_orders_customer (customer_id=?)
SEARCH o USING INTEGER PRIMARY KEY (rowid=?)   SEARCH i USING INDEX sqlite_autoindex_order_items_1 (order_id=?)
SEARCH c USING INTEGER PRIMARY KEY (rowid=?)   USE TEMP B-TREE FOR count(DISTINCT)
USE TEMP B-TREE FOR GROUP BY                   USE TEMP B-TREE FOR ORDER BY
USE TEMP B-TREE FOR count(DISTINCT)
USE TEMP B-TREE FOR ORDER BY
```
`ANALYZE` is run before each plan so the planner has table statistics. Without statistics, on six rows, SQLite kept scanning order_items first even with the index (see debugging log entry 3). With the index, the planner walks customers in key order, which also removes the temp B-tree for GROUP BY, and jumps straight to each customer's orders.

## Why indexes speed up reads and what they cost on writes
1. An index is a sorted B-tree of the indexed column with pointers to the rows, so `customer_id = ?` becomes a logarithmic SEARCH instead of a full-table SCAN.
2. Joins and filters on customer_id (customer order history, Q3) read only the matching rows, which matters as orders grow from 6 to millions.
3. The cost is extra disk space, and slower writes: every INSERT, DELETE and every UPDATE of customer_id must also update the index. So index only the columns that queries actually filter, join or sort on.
