"""Unit mix: per size class and climate kind, the number of units, their floor area and the
average street rate (rounded half up)."""
from __future__ import annotations

from fractions import Fraction

from lockbay.core.money import fmt, round_half_up
from lockbay.db import units_repo
from lockbay.services import sizes


def report(conn) -> list[str]:
    groups: dict[tuple[str, int], list] = {}
    for row in units_repo.listing(conn):
        groups.setdefault((row["size"], row["climate"]), []).append(row)
    if not groups:
        return ["no units"]
    out = []
    for (size, climate) in sorted(groups, key=lambda k: (sizes.order(k[0]), k[1])):
        rows = groups[(size, climate)]
        area = sum(r["width_ft"] * r["depth_ft"] for r in rows)
        avg = round_half_up(Fraction(sum(r["rate_cents"] for r in rows), len(rows)))
        kind = "climate" if climate else "standard"
        out.append(f"{size} | {kind} | {len(rows)} units | {area} sq ft | avg {fmt(avg)}")
    return out
