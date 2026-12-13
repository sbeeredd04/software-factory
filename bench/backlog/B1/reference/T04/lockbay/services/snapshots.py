"""Daily occupancy snapshots, for the occupancy trend.

`snapshot --on DAY` stores, for DAY, the number of units, the number of occupied units and the
monthly rent of the open leases (the rate each pays on DAY). Taking a snapshot of a day again
replaces it. The nightly run takes one each night (see nightly.py).
`occupancy-trend --from DAY --to DAY` lists the stored snapshots between those days.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.core.money import fmt
from lockbay.db import leases_repo, units_repo
from lockbay.db.connection import all_rows
from lockbay.reports.occupancy import percent
from lockbay.services import rates


def take(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    unit_rows = units_repo.listing(conn)
    active = leases_repo.active_on(conn, day)
    rent = sum(rates.rate_on(conn, lease, day) for lease in active)
    occupied = len({lease["unit_id"] for lease in active})
    conn.execute("INSERT INTO snapshots (day, units, occupied, rent_cents) VALUES (?, ?, ?, ?)"
                 " ON CONFLICT(day) DO UPDATE SET units = excluded.units, occupied = excluded.occupied,"
                 " rent_cents = excluded.rent_cents", (day, len(unit_rows), occupied, rent))
    return [f"snapshot {day}: {occupied} of {len(unit_rows)} units, rent {fmt(rent)}"]


def trend(conn, first_text: str, last_text: str) -> list[str]:
    first = dates.parse_day(first_text).isoformat()
    last = dates.parse_day(last_text).isoformat()
    if last < first:
        raise BadInput("--to is before --from")
    rows = all_rows(conn, "SELECT * FROM snapshots WHERE day BETWEEN ? AND ? ORDER BY day", (first, last))
    if not rows:
        return ["no snapshots"]
    return [f"{row['day']} | {row['occupied']}/{row['units']} | {percent(row['occupied'], row['units'])}% | "
            f"{fmt(row['rent_cents'])}" for row in rows]
