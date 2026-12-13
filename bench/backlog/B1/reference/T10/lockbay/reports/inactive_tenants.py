"""Tenants without an open lease whose last lease ended at least N days before DAY (default 365),
or who never had a lease and were added at least N days before DAY. These records may be
archived by hand. Ordered by tenant id; a tenant who still owes money is marked "owes"."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.db import leases_repo, tenants_repo
from lockbay.services import accounts


def report(conn, day_text: str, days: int) -> list[str]:
    if days <= 0:
        raise BadInput("--days must be more than 0")
    day = dates.parse_day(day_text)
    cutoff = dates.add_days(day, -days).isoformat()
    lines = []
    for tenant in tenants_repo.listing(conn):
        leases = leases_repo.for_tenant(conn, tenant["id"])
        if any(lease["end_on"] is None for lease in leases):
            continue
        last = max((lease["end_on"] for lease in leases), default=None)
        since = last or tenant["created_on"]
        if since > cutoff:
            continue
        owes = " | owes" if accounts.balance_cents(conn, tenant["id"]) > 0 else ""
        lines.append(f"{tenant['id']} | {'last lease ended ' + last if last else 'never leased'}{owes}")
    return lines or ["no inactive tenants"]
