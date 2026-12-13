"""Tenants holding unused credit (payments not yet applied to any invoice, less refunds),
largest first, then by tenant id, with a total."""
from __future__ import annotations

from lockbay.core.money import fmt
from lockbay.db import payments_repo, tenants_repo


def report(conn) -> list[str]:
    found = []
    for tenant in tenants_repo.listing(conn):
        cents = payments_repo.credit_of(conn, tenant["id"])
        if cents > 0:
            found.append((cents, tenant["id"]))
    if not found:
        return ["no credit held"]
    found.sort(key=lambda item: (-item[0], item[1]))
    lines = [f"{tenant_id} | {fmt(cents)}" for cents, tenant_id in found]
    lines.append(f"total | {fmt(sum(cents for cents, _ in found))}")
    return lines
