"""Housekeeping: trimming old gate log rows and searching the audit trail.

`purge-gate-log --before DAY` deletes gate checks older than DAY (DAY itself is kept).
`audit-search TEXT` lists audit lines whose action or detail contains TEXT, ignoring case,
oldest first.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.db.connection import all_rows
from lockbay.services import audit


def purge_gate_log(conn, before_text: str, day: str) -> list[str]:
    before = dates.parse_day(before_text).isoformat()
    cur = conn.execute("DELETE FROM gate_log WHERE day < ?", (before,))
    audit.record(conn, day, "purge-gate-log", f"{cur.rowcount} before {before}")
    noun = "row" if cur.rowcount == 1 else "rows"
    return [f"purged {cur.rowcount} {noun}"]


def search_audit(conn, text: str) -> list[str]:
    needle = ids.name(text, "search text").lower()
    rows = all_rows(conn, "SELECT * FROM audit_log ORDER BY id")
    hits = [row for row in rows if needle in row["action"].lower() or needle in row["detail"].lower()]
    if not hits:
        return ["no matches"]
    return [f"{row['day']} | {row['action']} | {row['detail']}" for row in hits]
