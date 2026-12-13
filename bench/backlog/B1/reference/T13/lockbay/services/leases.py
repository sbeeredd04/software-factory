"""Leases: moving a tenant into a unit and out again.

Move-in: the unit must exist and be available, the tenant must exist. The lease keeps the
unit's street rate of that day. The move-in invoice is created at once (see proration.py) and
the tenant's waitlist entry for that size class, if any, is removed.

Move-out: the lease must be open and the move-out day may not be before its start. The unit is
available again from the next day on the unit list. Rent already invoiced is not refunded.
When someone waits for that size class, the move-out says who is next.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import NotFound, Refused
from lockbay.core.money import fmt
from lockbay.db import leases_repo, waitlist_repo
from lockbay.services import audit, holds, insurance, military, invoices, promotions, proration, tenants, units


def get(conn, lease_id: int):
    row = leases_repo.get(conn, lease_id)
    if row is None:
        raise NotFound(f"no lease {lease_id}")
    return row


def move_in(conn, unit_id: str, tenant_id: str, day: str, plan_text: str | None,
            promo_text: str | None) -> list[str]:
    unit = units.get(conn, unit_id)
    tenant = tenants.get(conn, tenant_id)
    start = dates.parse_day(day)
    plan = insurance.parse_plan(plan_text)
    promo = promotions.valid(conn, promo_text, start.isoformat()) if promo_text else None
    lease_id, invoice_id = start_lease(conn, unit, tenant["id"], start, plan, promo, admin_fee=True)
    entry = waitlist_repo.waitlist_entry(conn, tenant["id"], unit["size"])
    if entry is not None:
        waitlist_repo.waitlist_delete(conn, entry["id"])
    audit.record(conn, start.isoformat(), "move-in", f"lease {lease_id} {unit['id']} {tenant['id']}")
    return started_lines(conn, lease_id, unit["id"], tenant["id"], start, invoice_id)


def start_lease(conn, unit, tenant_id: str, start, plan: str | None, promo, admin_fee: bool) -> tuple[int, int]:
    """Open a lease at the unit's street rate and create its prorated first invoice."""
    if unit["status"] != units.AVAILABLE:
        raise Refused(f"unit {unit['id']} is not available")
    holds.check_move_in(conn, unit["id"], tenant_id, start.isoformat())
    lease_id = leases_repo.insert(conn, unit["id"], tenant_id, start.isoformat(), unit["rate_cents"],
                                  plan, promo["code"] if promo else None)
    units.mark(conn, unit["id"], units.OCCUPIED)
    lease = leases_repo.get(conn, lease_id)
    amounts = proration.first_invoice_amounts(start, unit["rate_cents"], insurance.monthly_price(plan),
                                              promo["percent"] if promo else None)
    if not admin_fee:
        amounts["admin_fee_cents"] = 0
    amounts["discounts"] = military.discount_for(conn, tenant_id, amounts["rent_cents"])
    invoice_id = invoices.create(conn, lease=lease, period=dates.month_key(start), kind="move-in",
                                 issued_on=start.isoformat(), due_on=start.isoformat(), **amounts)
    return lease_id, invoice_id


def started_lines(conn, lease_id: int, unit_id: str, tenant_id: str, start, invoice_id: int) -> list[str]:
    invoice = invoices.get(conn, invoice_id)
    return [f"lease {lease_id}: {unit_id} to {tenant_id} from {start.isoformat()}",
            f"invoice {invoice_id}: {fmt(invoices.total(conn, invoice))} due {invoice['due_on']}"]


def transfer(conn, lease_id: int, unit_id: str, day: str) -> list[str]:
    """Move the tenant of an open lease to another unit: no admin fee, same plan, no promotion."""
    old = get(conn, lease_id)
    unit = units.get(conn, unit_id)
    start = dates.parse_day(day)
    if old["end_on"] is not None:
        raise Refused(f"lease {lease_id} already ended on {old['end_on']}")
    if start.isoformat() <= old["start_on"]:
        raise Refused(f"a transfer must be after the lease start ({old['start_on']})")
    end_on = dates.add_days(start, -1).isoformat()
    if unit["status"] != units.AVAILABLE:
        raise Refused(f"unit {unit['id']} is not available")
    holds.check_move_in(conn, unit["id"], old["tenant_id"], start.isoformat())
    leases_repo.end(conn, lease_id, end_on)
    units.mark(conn, old["unit_id"], units.AVAILABLE)
    new_id, invoice_id = start_lease(conn, unit, old["tenant_id"], start, old["insurance_plan"], None,
                                     admin_fee=False)
    audit.record(conn, start.isoformat(), "transfer", f"lease {lease_id} -> {new_id} {unit['id']}")
    return [f"lease {lease_id} ended on {end_on}"] + started_lines(conn, new_id, unit["id"], old["tenant_id"],
                                                                   start, invoice_id)


def move_out(conn, lease_id: int, day: str) -> list[str]:
    lease = get(conn, lease_id)
    leave = dates.parse_day(day)
    if lease["end_on"] is not None:
        raise Refused(f"lease {lease_id} already ended on {lease['end_on']}")
    if leave.isoformat() < lease["start_on"]:
        raise Refused(f"lease {lease_id} starts on {lease['start_on']}")
    leases_repo.end(conn, lease_id, leave.isoformat())
    units.mark(conn, lease["unit_id"], units.AVAILABLE)
    audit.record(conn, leave.isoformat(), "move-out", f"lease {lease_id} {lease['unit_id']}")
    lines = [f"lease {lease_id} ended on {leave.isoformat()}"]
    unit = units.get(conn, lease["unit_id"])
    waiting = waitlist_repo.waitlist_for_size(conn, unit["size"])
    if waiting:
        lines.append(f"waitlist: {waiting[0]['tenant_id']} is next for {unit['size']}")
    return lines


def describe(row) -> str:
    state = f"ended {row['end_on']}" if row["end_on"] else "open"
    return (f"{row['id']} | {row['unit_id']} | {row['tenant_id']} | {row['start_on']} | {state} | "
            f"{fmt(row['rate_cents'])}")


def listing(conn, open_only: bool) -> list[str]:
    rows = leases_repo.listing(conn, open_only)
    if not rows:
        return ["no leases"]
    return [describe(row) for row in rows]
