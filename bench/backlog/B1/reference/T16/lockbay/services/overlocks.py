"""Overlock padlocks.

The facility owns numbered padlocks (serials such as L-0042). The overlock sweep on a day puts a
free lock on every unit whose open lease belongs to a tenant who is locked out (overlocked or
in lien) and has no lock yet, units in id order, locks in serial order. It also takes the lock
off every unit whose tenant is no longer locked out or whose lease has ended. When locks run
out, the units left without one are listed as "no lock left".
"""
from __future__ import annotations

import re

from lockbay.core import dates
from lockbay.core.errors import BadInput, Refused
from lockbay.db import leases_repo, locks_repo
from lockbay.services import audit, delinquency

SERIAL = re.compile(r"^L-\d{4}$")


def add(conn, serial: str, day: str) -> list[str]:
    value = (serial or "").strip().upper()
    if not SERIAL.match(value):
        raise BadInput(f"bad lock serial: {serial!r}")
    if locks_repo.get(conn, value) is not None:
        raise Refused(f"lock {value} already exists")
    locks_repo.insert(conn, value)
    audit.record(conn, day, "add-lock", value)
    return [f"lock {value} added"]


def units_to_lock(conn, day) -> list[str]:
    out = []
    for lease in leases_repo.listing(conn, open_only=True):
        if delinquency.locked_out(conn, lease["tenant_id"], day):
            out.append(lease["unit_id"])
    return sorted(out)


def sweep(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    wanted = set(units_to_lock(conn, day))
    lines = []
    for lock in locks_repo.placed(conn):
        if lock["unit_id"] not in wanted:
            lines.append(f"remove {lock['serial']} from {lock['unit_id']}")
            locks_repo.place(conn, lock["serial"], None, None)
    free = [row["serial"] for row in locks_repo.free(conn)]
    for unit_id in sorted(wanted):
        if locks_repo.on_unit(conn, unit_id) is not None:
            continue
        if not free:
            lines.append(f"no lock left for {unit_id}")
            continue
        serial = free.pop(0)
        locks_repo.place(conn, serial, unit_id, day.isoformat())
        lines.append(f"place {serial} on {unit_id}")
    if lines:
        audit.record(conn, day.isoformat(), "overlock-sweep", f"{len(lines)} actions")
    return lines or ["nothing to do"]


def listing(conn) -> list[str]:
    rows = locks_repo.all_locks(conn)
    if not rows:
        return ["no locks"]
    return [f"{row['serial']} | {row['unit_id'] or 'free'}" + (f" | since {row['placed_on']}" if row["unit_id"] else "")
            for row in rows]
