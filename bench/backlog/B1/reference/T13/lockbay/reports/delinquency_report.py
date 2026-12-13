"""Delinquency on a day: tenants with something overdue, most days overdue first (ties by
tenant id): amount overdue, days overdue and standing."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import tenants_repo
from lockbay.services import delinquency


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    rows = []
    for tenant in tenants_repo.listing(conn):
        days, amount = delinquency.overdue(conn, tenant["id"], day)
        if days > 0:
            rows.append((-days, tenant["id"], amount, delinquency.standing_for(days)))
    if not rows:
        return ["nobody is behind"]
    return [f"{tenant_id} | {fmt(amount)} | {-neg} days | {standing}"
            for neg, tenant_id, amount, standing in sorted(rows)]
