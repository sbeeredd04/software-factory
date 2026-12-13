"""Storage units: adding them, their street rate and the unit list."""
from __future__ import annotations

from lockbay.core import ids
from lockbay.core.errors import NotFound, Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import leases_repo, units_repo
from lockbay.services import audit, sizes

AVAILABLE = "available"
OCCUPIED = "occupied"


def get(conn, unit_id: str):
    row = units_repo.get(conn, ids.unit_id(unit_id))
    if row is None:
        raise NotFound(f"no unit {unit_id}")
    return row


def add(conn, unit_id: str, dims: str, rate: str, climate: bool, day: str) -> list[str]:
    unit_id = ids.unit_id(unit_id)
    width, depth = sizes.parse_dims(dims)
    rate_cents = parse_amount(rate)
    if units_repo.get(conn, unit_id) is not None:
        raise Refused(f"unit {unit_id} already exists")
    size = sizes.class_for_area(width * depth)
    units_repo.insert(conn, unit_id, size, width, depth, climate, rate_cents, day)
    audit.record(conn, day, "add-unit", f"{unit_id} {size} {width}x{depth} {fmt(rate_cents)}")
    return [f"unit {unit_id} added ({size}, {width}x{depth})"]


def set_rate(conn, unit_id: str, rate: str, day: str) -> list[str]:
    """Change the street rate. Only later move-ins pay it; current leases keep their own rate."""
    unit = get(conn, unit_id)
    rate_cents = parse_amount(rate)
    units_repo.set_rate(conn, unit["id"], rate_cents)
    audit.record(conn, day, "set-rate", f"{unit['id']} {fmt(unit['rate_cents'])} -> {fmt(rate_cents)}")
    return [f"unit {unit['id']} rate {fmt(rate_cents)}"]


def describe(row) -> str:
    climate = "climate" if row["climate"] else "standard"
    return (f"{row['id']} | {row['size']} | {row['width_ft']}x{row['depth_ft']} | {climate} | "
            f"{fmt(row['rate_cents'])} | {row['status']}")


def listing(conn, size: str | None, available_only: bool, climate_only: bool) -> list[str]:
    size = sizes.parse_class(size) if size else None
    rows = units_repo.listing(conn, size=size, status=AVAILABLE if available_only else None,
                              climate=True if climate_only else None)
    if not rows:
        return ["no units"]
    return [describe(row) for row in rows]


def show(conn, unit_id: str) -> list[str]:
    unit = get(conn, unit_id)
    lines = [describe(unit)]
    lease = leases_repo.open_for_unit(conn, unit["id"])
    if lease is not None:
        lines.append(f"lease {lease['id']} | {lease['tenant_id']} | since {lease['start_on']}")
    return lines


def mark(conn, unit_id: str, status: str) -> None:
    units_repo.set_status(conn, unit_id, status)
