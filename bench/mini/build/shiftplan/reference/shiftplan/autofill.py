"""Filling the rota automatically (F8)."""
from shiftplan import assigning, hours_rule, shifts


def auto_fill(planner) -> list:
    made = []
    for shift in sorted(planner._shifts.values(), key=shifts.order_key):
        week = hours_rule.week_of(shift)
        while len(planner._assignments[shift["id"]]) < shift["needed"]:
            allowed = [n for n in planner._people if assigning.problem(planner, shift["id"], n) is None]
            if not allowed:
                break
            pick = min(allowed, key=lambda n: (hours_rule.week_hours(planner, n, week), n))
            assigning.assign(planner, shift["id"], pick)
            made.append((shift["id"], pick))
    return made
