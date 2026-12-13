"""Unit features and finding a unit for a customer.

A unit may have any of these features: alarm, drive-up, elevator, ground-floor, power.
`find-units` lists available units that have every feature asked for (and the size class and
climate control, when asked), cheapest first, then by unit id.
"""
from __future__ import annotations

from lockbay.core.errors import BadInput, NotFound
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, sizes, units

FEATURES = ("alarm", "drive-up", "elevator", "ground-floor", "power")


def parse_feature(text: str) -> str:
    value = text.strip().lower()
    if value not in FEATURES:
        raise BadInput(f"unknown feature: {text!r}")
    return value


def features_of(conn, unit_id: str) -> list[str]:
    rows = all_rows(conn, "SELECT feature FROM unit_features WHERE unit_id = ? ORDER BY feature", (unit_id,))
    return [row["feature"] for row in rows]


def add(conn, unit_id: str, feature_text: str, day: str) -> list[str]:
    unit = units.get(conn, unit_id)
    feature = parse_feature(feature_text)
    conn.execute("INSERT OR IGNORE INTO unit_features (unit_id, feature) VALUES (?, ?)", (unit["id"], feature))
    audit.record(conn, day, "feature", f"{unit['id']} +{feature}")
    return [f"unit {unit['id']}: " + ", ".join(features_of(conn, unit["id"]))]


def remove(conn, unit_id: str, feature_text: str, day: str) -> list[str]:
    unit = units.get(conn, unit_id)
    feature = parse_feature(feature_text)
    if one(conn, "SELECT 1 FROM unit_features WHERE unit_id = ? AND feature = ?", (unit["id"], feature)) is None:
        raise NotFound(f"unit {unit['id']} has no {feature}")
    conn.execute("DELETE FROM unit_features WHERE unit_id = ? AND feature = ?", (unit["id"], feature))
    audit.record(conn, day, "feature", f"{unit['id']} -{feature}")
    left = features_of(conn, unit["id"])
    return [f"unit {unit['id']}: " + (", ".join(left) if left else "no features")]


def find(conn, size: str | None, wanted: list[str], climate: bool) -> list[str]:
    size_class = sizes.parse_class(size) if size else None
    needs = sorted({parse_feature(text) for text in wanted})
    found = []
    for row in all_rows(conn, "SELECT * FROM units WHERE status = ?", (units.AVAILABLE,)):
        if size_class and row["size"] != size_class:
            continue
        if climate and not row["climate"]:
            continue
        have = features_of(conn, row["id"])
        if all(need in have for need in needs):
            found.append((row["rate_cents"], row["id"], row, have))
    if not found:
        return ["no units match"]
    found.sort(key=lambda item: (item[0], item[1]))
    return [f"{row['id']} | {row['size']} | {fmt(rate)} | " + (", ".join(have) if have else "-")
            for rate, _, row, have in found]
