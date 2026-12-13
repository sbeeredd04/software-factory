"""Street rate per square foot by size class: units, square feet, the average monthly street rate
per square foot (total rate / total area, in cents rounded half up, shown as money) and the
cheapest and dearest unit rate of the class."""
from __future__ import annotations

from fractions import Fraction

from lockbay.core.money import fmt, round_half_up
from lockbay.db import units_repo
from lockbay.services import sizes


def report(conn) -> list[str]:
    rows = units_repo.listing(conn)
    if not rows:
        return ["no units"]
    lines = []
    for size in sizes.CLASSES:
        group = [row for row in rows if row["size"] == size]
        if not group:
            continue
        area = sum(row["width_ft"] * row["depth_ft"] for row in group)
        rate = sum(row["rate_cents"] for row in group)
        per = round_half_up(Fraction(rate, area))
        low = min(row["rate_cents"] for row in group)
        high = max(row["rate_cents"] for row in group)
        lines.append(f"{size} | {len(group)} units | {area} sqft | {fmt(per)} per sqft | {fmt(low)} to {fmt(high)}")
    return lines
