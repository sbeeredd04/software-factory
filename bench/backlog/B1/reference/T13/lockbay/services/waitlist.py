"""Waitlists, one per size class. Tenants wait in the order they were added (same day: the
order of entry). A tenant appears at most once per size class. Moving into a unit of that
class takes the tenant off that list."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import NotFound, Refused
from lockbay.db import waitlist_repo
from lockbay.services import audit, sizes, tenants


def add(conn, tenant_id: str, size_text: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    size = sizes.parse_class(size_text)
    day = dates.parse_day(day_text).isoformat()
    if waitlist_repo.waitlist_entry(conn, tenant["id"], size) is not None:
        raise Refused(f"{tenant['id']} is already waiting for {size}")
    waitlist_repo.waitlist_insert(conn, tenant["id"], size, day)
    position = len(waitlist_repo.waitlist_for_size(conn, size))
    audit.record(conn, day, "waitlist", f"{tenant['id']} {size}")
    return [f"{tenant['id']} is number {position} for {size}"]


def remove(conn, tenant_id: str, size_text: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    size = sizes.parse_class(size_text)
    entry = waitlist_repo.waitlist_entry(conn, tenant["id"], size)
    if entry is None:
        raise NotFound(f"{tenant['id']} is not waiting for {size}")
    waitlist_repo.waitlist_delete(conn, entry["id"])
    audit.record(conn, dates.parse_day(day_text).isoformat(), "waitlist-remove", f"{tenant['id']} {size}")
    return [f"{tenant['id']} removed from {size}"]


def listing(conn, size_text: str | None) -> list[str]:
    if size_text:
        size = sizes.parse_class(size_text)
        rows = waitlist_repo.waitlist_for_size(conn, size)
    else:
        rows = sorted(waitlist_repo.waitlist_all(conn), key=lambda r: (sizes.order(r["size"]), r["added_on"], r["id"]))
    if not rows:
        return ["nobody waiting"]
    out, position, last_size = [], 0, None
    for row in rows:
        position = position + 1 if row["size"] == last_size else 1
        last_size = row["size"]
        out.append(f"{row['size']} | {position} | {row['tenant_id']} | since {row['added_on']}")
    return out
