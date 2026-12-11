"""Coverage report (F9)."""
from shiftplan import shifts


def coverage(planner) -> list:
    report = []
    for shift in sorted(planner._shifts.values(), key=shifts.order_key):
        filled = len(planner._assignments[shift["id"]])
        report.append({"shift_id": shift["id"], "needed": shift["needed"], "filled": filled,
                       "missing": shift["needed"] - filled})
    return report


def gaps(planner) -> list:
    return [row for row in coverage(planner) if row["missing"] > 0]
