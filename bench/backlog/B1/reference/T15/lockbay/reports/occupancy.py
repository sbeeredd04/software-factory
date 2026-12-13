"""Occupancy by size class: occupied units over all units, as a whole percentage rounded down.
Classes without units are not shown; the last line covers every unit."""
from __future__ import annotations

from lockbay.db import units_repo
from lockbay.services import sizes


def percent(part: int, whole: int) -> int:
    return part * 100 // whole if whole else 0


def report(conn) -> list[str]:
    counts = units_repo.count_by_size(conn)
    if not counts:
        return ["no units"]
    lines, all_units, all_occupied = [], 0, 0
    for size in sorted(counts, key=sizes.order):
        statuses = counts[size]
        units = sum(statuses.values())
        occupied = statuses.get("occupied", 0)
        all_units += units
        all_occupied += occupied
        lines.append(f"{size} | {occupied} of {units} occupied | {percent(occupied, units)}%")
    lines.append(f"all | {all_occupied} of {all_units} occupied | {percent(all_occupied, all_units)}%")
    return lines
