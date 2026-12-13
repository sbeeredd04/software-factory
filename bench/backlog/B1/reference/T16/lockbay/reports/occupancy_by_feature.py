"""Occupancy by unit feature: for each feature, how many units have it and how many of those are
occupied, with the percentage (rounded half up). Features no unit has are left out."""
from __future__ import annotations

from lockbay.db.connection import all_rows
from lockbay.reports.occupancy import percent
from lockbay.services import features


def report(conn) -> list[str]:
    lines = []
    for feature in features.FEATURES:
        rows = all_rows(conn, "SELECT u.status FROM units u JOIN unit_features f ON f.unit_id = u.id"
                              " WHERE f.feature = ?", (feature,))
        if not rows:
            continue
        occupied = sum(1 for row in rows if row["status"] == "occupied")
        lines.append(f"{feature} | {occupied} of {len(rows)} occupied | {percent(occupied, len(rows))}%")
    return lines or ["no unit has features"]
