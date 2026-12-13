"""Temporary gate codes for vendors (movers, pest control, the roof repair crew).

A vendor code is six digits, valid from one day to another (both included, at most 30 days).
It may not equal any tenant's code. At the gate it opens on its valid days, regardless of any
tenant's account, and answers "open: vendor NAME"; outside them it answers
"denied: expired code".
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import Refused
from lockbay.db import outbox_repo, tenants_repo
from lockbay.services import audit

MAX_DAYS = 30


def add(conn, code_text: str, vendor: str, start: str, until: str, day: str) -> list[str]:
    code = ids.gate_code(code_text)
    name = ids.name(vendor, "vendor")
    first = dates.parse_day(start)
    last = dates.parse_day(until)
    if last < first:
        raise Refused("the code would end before it starts")
    if dates.days_between(first, last) + 1 > MAX_DAYS:
        raise Refused(f"a vendor code lasts at most {MAX_DAYS} days")
    if tenants_repo.by_gate_code(conn, code) is not None or outbox_repo.vendor_code(conn, code) is not None:
        raise Refused(f"code {code} is taken")
    outbox_repo.vendor_code_insert(conn, code, name, first.isoformat(), last.isoformat())
    audit.record(conn, day, "vendor-code", f"{name} {first.isoformat()}..{last.isoformat()}")
    return [f"vendor code {code} for {name} from {first.isoformat()} to {last.isoformat()}"]


def decide(conn, code: str, day) -> str | None:
    """The gate answer for a vendor code, or None when the code is not a vendor's."""
    row = outbox_repo.vendor_code(conn, code)
    if row is None:
        return None
    if row["valid_from"] <= day.isoformat() <= row["valid_until"]:
        return f"open: vendor {row['vendor']}"
    return "denied: expired code"


def listing(conn) -> list[str]:
    rows = outbox_repo.vendor_codes(conn)
    if not rows:
        return ["no vendor codes"]
    return [f"{row['code']} | {row['vendor']} | {row['valid_from']} to {row['valid_until']}" for row in rows]
