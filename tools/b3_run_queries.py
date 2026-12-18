"""Run sql/b3_queries.sql statement by statement on a freshly seeded in-memory DB and print every result.

Usage (from the project folder):  python -m tools.b3_run_queries
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from repository import BASE_DIR, connect, create_schema

QUERY_FILE = BASE_DIR / "sql" / "b3_queries.sql"


def split_statements(sql_text: str):
    """Yield (leading comment lines, statement) pairs using sqlite3.complete_statement."""
    comments, buffer = [], ""
    for line in sql_text.splitlines():
        if not buffer and line.strip().startswith("--"):
            comments.append(line.strip()[2:].strip())
            continue
        if not buffer and not line.strip():
            continue
        buffer += line + "\n"
        if sqlite3.complete_statement(buffer):
            yield comments, buffer.strip()
            comments, buffer = [], ""


def print_table(cursor: sqlite3.Cursor, rows) -> None:
    headers = [d[0] for d in cursor.description]
    cells = [[("" if v is None else str(v)) for v in row] for row in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) if cells else len(h) for i, h in enumerate(headers)]
    print("  " + " | ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("  " + "-+-".join("-" * w for w in widths))
    for r in cells:
        print("  " + " | ".join(v.ljust(w) for v, w in zip(r, widths)))
    print(f"  ({len(cells)} row{'s' if len(cells) != 1 else ''})")


def run(path: Path = QUERY_FILE) -> None:
    conn = connect(":memory:")
    create_schema(conn)
    for comments, statement in split_statements(path.read_text(encoding="utf-8")):
        for c in comments:
            if c.startswith("Q") or c.startswith("Query plan"):
                print(f"\n=== {c}")
        first_line = statement.splitlines()[0]
        print(f"> {first_line}{' ...' if '\n' in statement else ''}")
        cur = conn.execute(statement)
        if statement.upper().startswith("EXPLAIN QUERY PLAN"):
            for row in cur.fetchall():
                print(f"  {row[3]}")
        elif cur.description:
            print_table(cur, cur.fetchall())
        elif statement.upper().startswith(("INSERT", "UPDATE", "DELETE")):
            print(f"  {cur.rowcount} row{'s' if cur.rowcount != 1 else ''} affected")
        else:
            print("  OK")


if __name__ == "__main__":
    run()
