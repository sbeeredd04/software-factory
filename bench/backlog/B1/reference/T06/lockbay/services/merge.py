"""Merging duplicate tenant records.

When the same person was entered twice, `merge-tenants KEEP DROP` moves everything of DROP to
KEEP: leases, invoices, payments, refunds, notes, letters, waitlist entries (an entry for a size
class KEEP already waits for is dropped, KEEP keeps the earlier place), tasks and the gate log.
DROP is then deleted; all its gate codes stop working. Both must exist and be different.
"""
from __future__ import annotations

from lockbay.core.errors import Refused
from lockbay.db import waitlist_repo
from lockbay.services import audit, tenants

MOVED_TABLES = ("leases", "invoices", "payments", "refunds", "notes", "letters", "tasks", "gate_log", "outbox")


def merge(conn, keep_id: str, drop_id: str, day: str) -> list[str]:
    keep = tenants.get(conn, keep_id)
    drop = tenants.get(conn, drop_id)
    if keep["id"] == drop["id"]:
        raise Refused("cannot merge a tenant into itself")
    moved = 0
    for table in MOVED_TABLES:
        cur = conn.execute(f"UPDATE {table} SET tenant_id = ? WHERE tenant_id = ?", (keep["id"], drop["id"]))
        moved += cur.rowcount
    for entry in waitlist_repo.waitlist_all(conn):
        if entry["tenant_id"] != drop["id"]:
            continue
        mine = waitlist_repo.waitlist_entry(conn, keep["id"], entry["size"])
        if mine is None:
            conn.execute("UPDATE waitlist SET tenant_id = ? WHERE id = ?", (keep["id"], entry["id"]))
        elif (entry["added_on"], entry["id"]) < (mine["added_on"], mine["id"]):
            waitlist_repo.waitlist_delete(conn, mine["id"])
            conn.execute("UPDATE waitlist SET tenant_id = ? WHERE id = ?", (keep["id"], entry["id"]))
        else:
            waitlist_repo.waitlist_delete(conn, entry["id"])
        moved += 1
    conn.execute("UPDATE leads SET tenant_id = ? WHERE tenant_id = ?", (keep["id"], drop["id"]))
    conn.execute("UPDATE holds SET tenant_id = ? WHERE tenant_id = ?", (keep["id"], drop["id"]))
    conn.execute("DELETE FROM autopay WHERE tenant_id = ?", (drop["id"],))
    conn.execute("DELETE FROM military WHERE tenant_id = ?", (drop["id"],))
    conn.execute("DELETE FROM gate_codes WHERE tenant_id = ?", (drop["id"],))
    conn.execute("DELETE FROM tenants WHERE id = ?", (drop["id"],))
    audit.record(conn, day, "merge", f"{drop['id']} into {keep['id']}")
    return [f"merged {drop['id']} into {keep['id']} ({moved} records)"]
