"""Tenants who insure their goods themselves.

Instead of a protection plan, a lease may carry a certificate of the tenant's own insurance:
`own-insurance LEASE --insurer NAME --policy NUMBER --expires DAY`. Adding a certificate
cancels the lease's protection plan (from the next monthly invoice, as any plan change). A
certificate must not be expired on the day it is added, and the lease must be open.
`expiring-certs --on DAY` lists open leases whose newest certificate expires within 30 days of
DAY or has expired, and no protection plan: those tenants must renew or take a plan.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import Refused
from lockbay.db import leases_repo
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, leases

WARN_DAYS = 30


def newest(conn, lease_id: int):
    return one(conn, "SELECT * FROM insurance_certs WHERE lease_id = ? ORDER BY expires_on DESC, id DESC LIMIT 1",
               (lease_id,))


def add(conn, lease_id: int, insurer: str, policy: str, expires_text: str, day_text: str) -> list[str]:
    lease = leases.get(conn, lease_id)
    who = ids.name(insurer, "insurer")
    number = ids.name(policy, "policy", 30)
    expires = dates.parse_day(expires_text).isoformat()
    day = dates.parse_day(day_text).isoformat()
    if lease["end_on"] is not None:
        raise Refused(f"lease {lease_id} has ended")
    if expires < day:
        raise Refused(f"certificate expired on {expires}")
    conn.execute("INSERT INTO insurance_certs (lease_id, insurer, policy, expires_on, added_on)"
                 " VALUES (?, ?, ?, ?, ?)", (lease_id, who, number, expires, day))
    lines = [f"lease {lease_id} insured by {who} until {expires}"]
    if lease["insurance_plan"]:
        leases_repo.set_insurance(conn, lease_id, None)
        lines.append(f"protection plan {lease['insurance_plan']} cancelled")
    audit.record(conn, day, "own-insurance", f"lease {lease_id} {who} {expires}")
    return lines


def expiring(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    limit = dates.add_days(day, WARN_DAYS).isoformat()
    lines = []
    for lease in leases_repo.listing(conn, True):
        if lease["insurance_plan"]:
            continue
        cert = newest(conn, lease["id"])
        if cert is None or cert["expires_on"] > limit:
            continue
        state = "expired" if cert["expires_on"] < day.isoformat() else "expires"
        lines.append(f"lease {lease['id']} | {lease['tenant_id']} | {cert['insurer']} | {state} {cert['expires_on']}")
    return lines or ["no certificates expiring"]


def listing(conn, lease_id: int) -> list[str]:
    leases.get(conn, lease_id)
    rows = all_rows(conn, "SELECT * FROM insurance_certs WHERE lease_id = ? ORDER BY expires_on, id", (lease_id,))
    if not rows:
        return ["no certificates"]
    return [f"{row['insurer']} | {row['policy']} | until {row['expires_on']}" for row in rows]
