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
            wash += 100

    rebate = 1500 if unit == "crate" else 3000
    if condition == "cracked":
        rebate = 0

    delay = 250 if window == "overdue" else 0
    return {
        "bay": bay,
        "wash_cents": wash,
        "rebate_cents": rebate,
        "delay_cents": delay,
    }


def tally(items):
    """Count containers on the dock after a sequence of scans."""
    return None
