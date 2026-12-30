"""Intake decisions for a pool of reusable shipping containers."""

from __future__ import annotations


def evaluate(case: str) -> dict[str, str | int]:
    pool, unit, condition, window = case.split("_")
    bay = {"clean": "stock", "soiled": "wash", "cracked": "repair"}[condition]
    if pool == "metro" and condition == "clean" and unit == "drum":
        bay = "seal"

    wash = 0
    if condition == "soiled":
        if unit == "crate":
            wash = 450
        else:
            wash = 1050 if pool == "island" else 800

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
    present = set()
    for tag, direction in items:
        if direction == "in":
            present.add(tag)
        else:
            present.discard(tag)
    return len(present)
