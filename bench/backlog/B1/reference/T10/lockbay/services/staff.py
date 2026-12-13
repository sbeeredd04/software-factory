"""Front-desk staff and their shifts.

Staff have an id (same form as a tenant id), a name and a role: clerk or manager. A shift is
clocked in and out with a time of day (HH:MM, 24-hour clock) on one day; a shift cannot span
midnight. A person can have one open shift at a time, and must clock out at a later time than
they clocked in. `hours --month` totals the closed shifts per person, in hours and minutes.
"""
from __future__ import annotations

import re

from lockbay.core import dates, ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.db.connection import all_rows, one
from lockbay.services import audit

ROLES = ("clerk", "manager")
TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def parse_time(text: str) -> int:
    match = TIME.match((text or "").strip())
    if not match:
        raise BadInput(f"bad time: {text!r} (use HH:MM)")
    return int(match.group(1)) * 60 + int(match.group(2))


def fmt_minutes(minutes: int) -> str:
    return f"{minutes // 60}h{minutes % 60:02d}"


def get(conn, staff_id: str):
    row = one(conn, "SELECT * FROM staff WHERE id = ?", (ids.tenant_id(staff_id),))
    if row is None:
        raise NotFound(f"no staff member {staff_id}")
    return row


def add(conn, staff_id: str, name: str, role: str, day: str) -> list[str]:
    key = ids.tenant_id(staff_id)
    who = ids.name(name)
    what = (role or "").strip().lower()
    if what not in ROLES:
        raise BadInput("role must be clerk or manager")
    if one(conn, "SELECT 1 FROM staff WHERE id = ?", (key,)) is not None:
        raise Refused(f"staff member {key} already exists")
    conn.execute("INSERT INTO staff (id, name, role) VALUES (?, ?, ?)", (key, who, what))
    audit.record(conn, day, "staff", f"{key} {what}")
    return [f"staff {key} added ({what})"]


def open_shift(conn, staff_id: str):
    return one(conn, "SELECT * FROM shifts WHERE staff_id = ? AND end_min IS NULL", (staff_id,))


def clock_in(conn, staff_id: str, at: str, day_text: str) -> list[str]:
    person = get(conn, staff_id)
    minute = parse_time(at)
    day = dates.parse_day(day_text).isoformat()
    if not person["active"]:
        raise Refused(f"{person['id']} no longer works here")
    if open_shift(conn, person["id"]) is not None:
        raise Refused(f"{person['id']} is already clocked in")
    conn.execute("INSERT INTO shifts (staff_id, day, start_min) VALUES (?, ?, ?)", (person["id"], day, minute))
    return [f"{person['id']} in at {at} on {day}"]


def clock_out(conn, staff_id: str, at: str, day_text: str) -> list[str]:
    person = get(conn, staff_id)
    minute = parse_time(at)
    day = dates.parse_day(day_text).isoformat()
    shift = open_shift(conn, person["id"])
    if shift is None:
        raise Refused(f"{person['id']} is not clocked in")
    if shift["day"] != day:
        raise Refused(f"the shift started on {shift['day']}; a shift cannot span midnight")
    if minute <= shift["start_min"]:
        raise Refused("clock-out must be after clock-in")
    conn.execute("UPDATE shifts SET end_min = ? WHERE id = ?", (minute, shift["id"]))
    return [f"{person['id']} out at {at}: {fmt_minutes(minute - shift['start_min'])}"]


def leave(conn, staff_id: str, day: str) -> list[str]:
    person = get(conn, staff_id)
    if open_shift(conn, person["id"]) is not None:
        raise Refused(f"{person['id']} is still clocked in")
    conn.execute("UPDATE staff SET active = 0 WHERE id = ?", (person["id"],))
    audit.record(conn, day, "staff-left", person["id"])
    return [f"{person['id']} no longer works here"]


def hours(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    key = f"{year:04d}-{mon:02d}"
    rows = all_rows(conn, "SELECT * FROM shifts WHERE end_min IS NOT NULL AND day LIKE ? ORDER BY staff_id",
                    (key + "-%",))
    if not rows:
        return ["no shifts"]
    totals: dict[str, list[int]] = {}
    for row in rows:
        entry = totals.setdefault(row["staff_id"], [0, 0])
        entry[0] += 1
        entry[1] += row["end_min"] - row["start_min"]
    lines = [f"{staff_id} | {count} shifts | {fmt_minutes(minutes)}" for staff_id, (count, minutes) in totals.items()]
    lines.append(f"total | {sum(c for c, _ in totals.values())} shifts | "
                 f"{fmt_minutes(sum(m for _, m in totals.values()))}")
    return lines


def listing(conn) -> list[str]:
    rows = all_rows(conn, "SELECT * FROM staff ORDER BY id")
    if not rows:
        return ["no staff"]
    return [f"{row['id']} | {row['name']} | {row['role']} | {'active' if row['active'] else 'left'}" for row in rows]
