"""Rent increases for existing leases.

An increase is announced with a notice day. It takes effect on the first day of a month: the
1st that is at least 30 days after the notice day (the notice day plus 30 days when that is a
1st, otherwise the 1st after it). Rules:

- the new rate must be higher than the rate the lease pays on the effective day;
- a lease gets at most one increase in any 12 months: refused when an earlier increase takes
  effect less than 365 days before the new one;
- the lease must still be open.

The monthly invoice charges the rate in effect on the 1st of its month.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import NotFound, Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import leases_repo, rates_repo
from lockbay.services import audit

NOTICE_DAYS = 30
MIN_DAYS_BETWEEN = 365


def effective_day(notice_on) -> object:
    return dates.first_on_or_after(dates.add_days(notice_on, NOTICE_DAYS))


def rate_on(conn, lease, day: str) -> int:
    """The monthly rate a lease pays on day."""
    rate = lease["rate_cents"]
    for change in rates_repo.rate_changes_for(conn, lease["id"]):
        if change["effective_on"] <= day:
            rate = change["rate_cents"]
    return rate


def raise_rate(conn, lease_id: int, amount: str, notice: str) -> list[str]:
    lease = leases_repo.get(conn, lease_id)
    if lease is None:
        raise NotFound(f"no lease {lease_id}")
    new_rate = parse_amount(amount)
    notice_on = dates.parse_day(notice)
    if lease["end_on"] is not None:
        raise Refused(f"lease {lease_id} has ended")
    effective = effective_day(notice_on)
    current = rate_on(conn, lease, effective.isoformat())
    if new_rate <= current:
        raise Refused(f"new rate must be above {fmt(current)}")
    for change in rates_repo.rate_changes_for(conn, lease_id):
        earlier = dates.from_iso(change["effective_on"])
        if abs(dates.days_between(earlier, effective)) < MIN_DAYS_BETWEEN:
            raise Refused(f"lease {lease_id} had an increase effective {change['effective_on']}")
    rates_repo.rate_change_insert(conn, lease_id, new_rate, notice_on.isoformat(), effective.isoformat())
    audit.record(conn, notice_on.isoformat(), "raise-rate", f"lease {lease_id} {fmt(current)} -> {fmt(new_rate)}")
    return [f"lease {lease_id} rate {fmt(new_rate)} from {effective.isoformat()}"]


def history(conn, lease_id: int) -> list[str]:
    lease = leases_repo.get(conn, lease_id)
    if lease is None:
        raise NotFound(f"no lease {lease_id}")
    lines = [f"{lease['start_on']} | {fmt(lease['rate_cents'])} | move-in"]
    for change in rates_repo.rate_changes_for(conn, lease_id):
        lines.append(f"{change['effective_on']} | {fmt(change['rate_cents'])} | notice {change['notice_on']}")
    return lines
