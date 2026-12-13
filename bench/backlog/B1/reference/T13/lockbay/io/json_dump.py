"""Whole-database dump to JSON and load into an empty database, for moving between machines.

The dump is an object with "schema" (the schema version) and one list of row objects per
table, rows in primary key order. Loading requires an empty database of the same schema
version.
"""
from __future__ import annotations

import json
from pathlib import Path

from lockbay.core.errors import BadInput, Refused
from lockbay.db import migrations

TABLES = ["units", "tenants", "leases", "invoices", "payments", "allocations", "refunds", "promotions",
          "rate_changes", "waitlist", "notes", "gate_log", "letters", "auctions", "work_orders", "settings",
          "products", "sales", "sale_lines", "stock_moves", "claims", "tasks", "counters", "audit_log"]


def table_names(conn) -> list[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    present = {row[0] for row in rows}
    ordered = [t for t in TABLES if t in present]
    return ordered + sorted(present - set(ordered))


def dump(conn, path: str) -> list[str]:
    data = {"schema": migrations.version(conn)}
    count = 0
    for table in table_names(conn):
        rows = [dict(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY rowid")]
        data[table] = rows
        count += len(rows)
    Path(path).write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    return [f"dumped {count} rows"]


def load(conn, path: str) -> list[str]:
    file = Path(path)
    if not file.exists():
        raise BadInput(f"no file {path}")
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BadInput(f"not a dump: {exc.msg}") from exc
    if data.get("schema") != migrations.version(conn):
        raise Refused(f"dump is schema {data.get('schema')}, database is {migrations.version(conn)}")
    tables = table_names(conn)
    for table in tables:
        if table == "counters":
            continue
        if conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]:
            raise Refused("database is not empty")
    conn.execute("DELETE FROM counters")
    count = 0
    for table in tables:
        for row in data.get(table, []):
            columns = ", ".join(row)
            marks = ", ".join("?" for _ in row)
            conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", list(row.values()))
            count += 1
    return [f"loaded {count} rows"]
