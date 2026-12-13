"""Yearly rent review: raising every long-standing lease at once.

`rate-sweep --percent N --notice DAY` raises the rent of every open lease that started at
least 12 months before the notice day, by N percent (1 to 15) of the rate it pays on the
effective day, rounded half up, but never above its unit's current street rate. The usual
increase rules of rates.py apply (effective the 1st at least 30 days after notice, one increase
in 365 days); a lease they refuse, or whose new rate would not be higher, is skipped. Each raised
lease gets an email in the outbox: "Your rent changes to X on DAY".
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.core.money import fmt, parse_percent, percent_of
from lockbay.db import leases_repo, outbox_repo, rates_repo, tenants_repo, units_repo
from lockbay.services import audit, rates

MIN_MONTHS = 12
MAX_PERCENT = 15


def candidate(lease, notice) -> bool:
    started = dates.from_iso(lease["start_on"])
    return dates.add_months(started, MIN_MONTHS) <= notice


def new_rate_for(conn, lease, percent: int, effective) -> int | None:
    current = rates.rate_on(conn, lease, effective.isoformat())
    street = units_repo.get(conn, lease["unit_id"])["rate_cents"]
    target = min(current + percent_of(current, percent), street)
    return target if target > current else None


def sweep(conn, percent_text: str, notice_text: str) -> list[str]:
    percent = parse_percent(percent_text, high=MAX_PERCENT)
    notice = dates.parse_day(notice_text)
    effective = rates.effective_day(notice)
    lines = []
    for lease in leases_repo.listing(conn, True):
        if not candidate(lease, notice):
            continue
        target = new_rate_for(conn, lease, percent, effective)
        if target is None:
            continue
        try:
            rates.raise_rate(conn, lease["id"], fmt(target), notice.isoformat())
        except Refused:
            continue
        tenant = tenants_repo.get(conn, lease["tenant_id"])
        subject = f"Your rent changes to {fmt(target)} on {effective.isoformat()}"
        ref = f"rate:{lease['id']}:{effective.isoformat()}"
        if not outbox_repo.queued(conn, ref):
            outbox_repo.queue(conn, notice.isoformat(), tenant["id"], tenant["email"], subject, ref)
        lines.append(f"lease {lease['id']} rate {fmt(target)} from {effective.isoformat()}")
    audit.record(conn, notice.isoformat(), "rate-sweep", f"{percent}% {len(lines)} leases")
    noun = "lease" if len(lines) == 1 else "leases"
    return lines + [f"{len(lines)} {noun} raised"]


def pending(conn, day_text: str) -> list[str]:
    """Increases announced but not yet in effect on DAY."""
    day = dates.parse_day(day_text).isoformat()
    lines = []
    for lease in leases_repo.listing(conn, True):
        for change in rates_repo.rate_changes_for(conn, lease["id"]):
            if change["effective_on"] > day:
                lines.append(f"lease {lease['id']} | {fmt(change['rate_cents'])} | from {change['effective_on']}")
    return lines or ["no pending increases"]
