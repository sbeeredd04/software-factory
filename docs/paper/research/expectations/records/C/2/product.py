"""Intake decisions for a pool of reusable shipping containers."""

from __future__ import annotations


def evaluate(case: str) -> dict[str, str | int]:
    pool, unit, condition, window = case.split("_")
    bay = {"clean": "stock", "soiled": "wash", "cracked": "repair"}[condition]
    if pool == "metro" and condition == "clean" and unit == "drum":
        bay = "seal"

    wash = 0
    if condition == "soiled":
        wash = 450 if unit == "crate" else 800
        if unit == "drum" and pool == "island":
            wash = 1050

    rebate = 1500 if unit == "crate" else 3000
    if condition == "cracked":
        rebate = 0
    elif pool == "inland" and unit == "crate" and condition == "soiled":
        rebate = 1200

    delay = 0
    if window == "overdue":
        delay = 250 if unit == "crate" else 500
    return {
        "bay": bay,
        "wash_cents": wash,
        "rebate_cents": rebate,
        "delay_cents": delay,
    }


def tally(items: list[list[str]]) -> int:
    """Count containers on the dock after a sequence of scans."""
    on_dock: set[str] = set()
    for tag, direction in items:
        if direction == "in":
            on_dock.add(tag)
        else:
            on_dock.discard(tag)
    return len(on_dock)
