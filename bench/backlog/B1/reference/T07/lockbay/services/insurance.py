"""Protection plans. A lease may carry one plan; its monthly price is billed with the rent.

    plan     coverage    per month
    p2000     2000.00         9.00
    p5000     5000.00        15.00
    p10000   10000.00        24.00

A plan change takes effect from the next monthly invoice; invoices already issued keep the
amount they were issued with.
"""
from __future__ import annotations

from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.core.money import fmt
from lockbay.db import leases_repo
from lockbay.services import audit

PLANS = {
    "p2000": (200000, 900),
    "p5000": (500000, 1500),
    "p10000": (1000000, 2400),
}


def parse_plan(text: str | None) -> str | None:
    """A plan name, or None for "none" / no value."""
    if text is None:
        return None
    value = text.strip().lower()
    if value in ("", "none"):
        return None
    if value not in PLANS:
        raise BadInput(f"unknown plan: {text!r}")
    return value


def monthly_price(plan: str | None) -> int:
    return PLANS[plan][1] if plan else 0


def listing() -> list[str]:
    return [f"{name} | covers {fmt(cover)} | {fmt(price)} a month" for name, (cover, price) in PLANS.items()]


def change(conn, lease_id: int, plan_text: str, day: str) -> list[str]:
    lease = leases_repo.get(conn, lease_id)
    if lease is None:
        raise NotFound(f"no lease {lease_id}")
    if lease["end_on"] is not None:
        raise Refused(f"lease {lease_id} has ended")
    plan = parse_plan(plan_text)
    leases_repo.set_insurance(conn, lease_id, plan)
    audit.record(conn, day, "insurance", f"lease {lease_id} {plan or 'none'}")
    return [f"lease {lease_id} insurance {plan or 'none'}"]
