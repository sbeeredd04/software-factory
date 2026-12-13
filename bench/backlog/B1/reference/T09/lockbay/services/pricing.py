"""Street-rate advice by size class, from occupancy.

    occupancy 90% or more    raise   the class's average street rate plus 5%
    occupancy 70% or less    lower   the average minus 5%
    otherwise                hold    the average

The average is over all units of the class, rounded half up to the cent; the suggested rate is
rounded half up as well. Advice only: nothing is changed.
"""
from __future__ import annotations

from fractions import Fraction

from lockbay.core.money import fmt, round_half_up
from lockbay.db import units_repo
from lockbay.reports.occupancy import percent
from lockbay.services import sizes

HIGH, LOW, STEP = 90, 70, 5


def advise(conn) -> list[str]:
    rows = units_repo.listing(conn)
    if not rows:
        return ["no units"]
    by_size: dict[str, list] = {}
    for row in rows:
        by_size.setdefault(row["size"], []).append(row)
    out = []
    for size in sorted(by_size, key=sizes.order):
        group = by_size[size]
        occupied = sum(1 for r in group if r["status"] == "occupied")
        share = percent(occupied, len(group))
        average = round_half_up(Fraction(sum(r["rate_cents"] for r in group), len(group)))
        if share >= HIGH:
            action, rate = "raise", round_half_up(Fraction(average * (100 + STEP), 100))
        elif share <= LOW:
            action, rate = "lower", round_half_up(Fraction(average * (100 - STEP), 100))
        else:
            action, rate = "hold", average
        out.append(f"{size} | {share}% | {action} | {fmt(rate)}")
    return out
