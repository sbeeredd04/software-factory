"""Lien auctions.

An auction can be scheduled for an open lease whose tenant has lien standing on the scheduling
day (see delinquency.py). It is held 14 days later, at the earliest. Until then it can be
cancelled (for example when the tenant pays up). Holding it records the proceeds as a payment
of method "auction" by the tenant, applied like any payment, and ends the lease on that day.
A lease has at most one scheduled auction.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import NotFound, Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import ops_repo, payments_repo
from lockbay.services import audit, delinquency, leases, payments

NOTICE_DAYS = 14


def get(conn, auction_id: int):
    row = ops_repo.auction_get(conn, auction_id)
    if row is None:
        raise NotFound(f"no auction {auction_id}")
    return row


def schedule(conn, lease_id: int, day_text: str) -> list[str]:
    lease = leases.get(conn, lease_id)
    day = dates.parse_day(day_text)
    if lease["end_on"] is not None:
        raise Refused(f"lease {lease_id} has ended")
    if ops_repo.auction_for_lease(conn, lease_id) is not None:
        raise Refused(f"lease {lease_id} already has an auction")
    if delinquency.standing(conn, lease["tenant_id"], day) != "lien":
        raise Refused(f"{lease['tenant_id']} is not in lien")
    auction_on = dates.add_days(day, NOTICE_DAYS).isoformat()
    auction_id = ops_repo.auction_insert(conn, lease_id, day.isoformat(), auction_on)
    audit.record(conn, day.isoformat(), "auction", f"lease {lease_id} on {auction_on}")
    return [f"auction {auction_id}: lease {lease_id} on {auction_on}"]


def cancel(conn, auction_id: int, day_text: str) -> list[str]:
    row = get(conn, auction_id)
    day = dates.parse_day(day_text).isoformat()
    if row["status"] != "scheduled":
        raise Refused(f"auction {auction_id} is {row['status']}")
    ops_repo.auction_close(conn, auction_id, "cancelled", day, None)
    audit.record(conn, day, "auction-cancel", f"auction {auction_id}")
    return [f"auction {auction_id} cancelled"]


def hold(conn, auction_id: int, amount: str, day_text: str) -> list[str]:
    row = get(conn, auction_id)
    day = dates.parse_day(day_text)
    proceeds = parse_amount(amount, allow_zero=True)
    if row["status"] != "scheduled":
        raise Refused(f"auction {auction_id} is {row['status']}")
    if day.isoformat() < row["auction_on"]:
        raise Refused(f"auction {auction_id} is on {row['auction_on']}")
    lease = leases.get(conn, row["lease_id"])
    if proceeds:
        payment_id = payments_repo.insert(conn, lease["tenant_id"], day.isoformat(), proceeds, "auction")
        payments.allocate(conn, lease["tenant_id"], payment_id, proceeds, day.isoformat())
    ops_repo.auction_close(conn, auction_id, "held", day.isoformat(), proceeds)
    leases.move_out(conn, lease["id"], day.isoformat())
    audit.record(conn, day.isoformat(), "auction-held", f"auction {auction_id} {fmt(proceeds)}")
    return [f"auction {auction_id} held: {fmt(proceeds)}", f"lease {lease['id']} ended on {day.isoformat()}"]


def listing(conn) -> list[str]:
    rows = ops_repo.auctions(conn)
    if not rows:
        return ["no auctions"]
    out = []
    for row in rows:
        extra = f" | {fmt(row['proceeds_cents'])}" if row["status"] == "held" else ""
        out.append(f"{row['id']} | lease {row['lease_id']} | {row['auction_on']} | {row['status']}{extra}")
    return out
