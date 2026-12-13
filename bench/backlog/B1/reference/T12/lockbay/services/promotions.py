"""Move-in promotions: a code worth a percentage off the rent of the move-in invoice.

A code may have a last day (--until); after that day it can no longer be used. A code can be
used by any number of move-ins while it is valid.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import NotFound, Refused
from lockbay.core.money import parse_percent
from lockbay.db import promotions_repo
from lockbay.services import audit


def add(conn, code: str, percent: str, until: str | None, day: str) -> list[str]:
    code = ids.promo_code(code)
    value = parse_percent(percent)
    until_on = dates.parse_day(until).isoformat() if until else None
    if promotions_repo.promo_get(conn, code) is not None:
        raise Refused(f"promotion {code} already exists")
    promotions_repo.promo_insert(conn, code, value, until_on, day)
    audit.record(conn, day, "add-promo", f"{code} {value}%")
    suffix = f" until {until_on}" if until_on else ""
    return [f"promotion {code} added: {value}% off{suffix}"]


def valid(conn, code: str, day: str):
    """The promotion row when code can be used on day; raises otherwise."""
    code = ids.promo_code(code)
    row = promotions_repo.promo_get(conn, code)
    if row is None:
        raise NotFound(f"no promotion {code}")
    if row["until_on"] and day > row["until_on"]:
        raise Refused(f"promotion {code} ended on {row['until_on']}")
    return row


def listing(conn) -> list[str]:
    rows = promotions_repo.promo_list(conn)
    if not rows:
        return ["no promotions"]
    return [f"{row['code']} | {row['percent']}% | {('until ' + row['until_on']) if row['until_on'] else 'open'}"
            for row in rows]
