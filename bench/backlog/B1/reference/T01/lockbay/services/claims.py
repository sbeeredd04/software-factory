"""Protection plan claims.

A claim is filed against a lease that has a plan on the claim day. The plan pays at most its
coverage per lease per calendar year: a claim is approved up to what is left of that, and the
rest is not paid. A lease without a plan cannot claim.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import claims_repo
from lockbay.services import audit, insurance, leases


def file_claim(conn, lease_id: int, amount: str, day_text: str) -> list[str]:
    lease = leases.get(conn, lease_id)
    asked = parse_amount(amount)
    day = dates.parse_day(day_text)
    plan = lease["insurance_plan"]
    if not plan:
        raise Refused(f"lease {lease_id} has no protection plan")
    if day.isoformat() < lease["start_on"] or (lease["end_on"] and day.isoformat() > lease["end_on"]):
        raise Refused(f"lease {lease_id} is not active on {day.isoformat()}")
    coverage = insurance.PLANS[plan][0]
    used = claims_repo.approved_in_year(conn, lease_id, day.year)
    approved = max(0, min(asked, coverage - used))
    claim_id = claims_repo.insert(conn, lease_id, day.isoformat(), asked, approved, plan)
    audit.record(conn, day.isoformat(), "claim", f"lease {lease_id} {fmt(approved)} of {fmt(asked)}")
    if approved == asked:
        return [f"claim {claim_id}: {fmt(approved)} approved"]
    return [f"claim {claim_id}: {fmt(approved)} approved of {fmt(asked)} (limit reached)"]


def listing(conn, lease_id: int) -> list[str]:
    leases.get(conn, lease_id)
    rows = claims_repo.for_lease(conn, lease_id)
    if not rows:
        return ["no claims"]
    return [f"{row['id']} | {row['day']} | {row['plan']} | asked {fmt(row['asked_cents'])} | "
            f"approved {fmt(row['approved_cents'])}" for row in rows]
