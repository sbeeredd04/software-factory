"""How far behind a tenant is.

On a day, a tenant's overdue invoices are those with a balance whose due day is before that
day. Days overdue is the largest number of days since such a due day. Standing:

    current      nothing overdue
    late         1 to 30 days overdue
    overlocked   31 to 60 days overdue (the gate refuses their codes)
    lien         more than 60 days overdue (the gate refuses them too)
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.services import invoices

OVERLOCK_AFTER = 30
LIEN_AFTER = 60


def overdue(conn, tenant_id: str, day) -> tuple[int, int]:
    """(days overdue, amount overdue) on day."""
    worst, amount = 0, 0
    for row in invoices.open_invoices(conn, tenant_id):
        due = dates.from_iso(row["due_on"])
        late = dates.days_between(due, day)
        if late <= 0:
            continue
        worst = max(worst, late)
        amount += invoices.balance(conn, row)
    return worst, amount


def standing_for(days: int) -> str:
    if days > LIEN_AFTER:
        return "lien"
    if days > OVERLOCK_AFTER:
        return "overlocked"
    if days > 0:
        return "late"
    return "current"


def standing(conn, tenant_id: str, day) -> str:
    return standing_for(overdue(conn, tenant_id, day)[0])


def locked_out(conn, tenant_id: str, day) -> bool:
    return standing(conn, tenant_id, day) in ("overlocked", "lien")
