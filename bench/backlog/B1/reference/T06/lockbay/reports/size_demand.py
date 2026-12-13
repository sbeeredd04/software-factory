"""Demand by size class: for each size class that has units, the number of units, how many are
available, and how many waitlist entries ask for it. A class is marked "short" when more people
wait for it than there are available units."""
from __future__ import annotations

from lockbay.db.connection import all_rows


def counts(conn) -> dict[str, list[int]]:
    found: dict[str, list[int]] = {}
    for row in all_rows(conn, "SELECT size, status FROM units"):
        pair = found.setdefault(row["size"], [0, 0, 0])
        pair[0] += 1
        if row["status"] == "available":
            pair[1] += 1
    for row in all_rows(conn, "SELECT size, COUNT(*) AS n FROM waitlist GROUP BY size"):
        if row["size"] in found:
            found[row["size"]][2] = row["n"]
    return found


def report(conn) -> list[str]:
    found = counts(conn)
    if not found:
        return ["no units"]
    lines = []
    for size, (units, available, waiting) in sorted(found.items()):
        mark = " | short" if waiting > available else ""
        lines.append(f"{size} | {units} units | {available} available | {waiting} waiting{mark}")
    return lines
