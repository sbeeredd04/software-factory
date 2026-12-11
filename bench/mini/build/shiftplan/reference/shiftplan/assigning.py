"""Putting people on shifts and taking them off (F3)."""
from shiftplan import hours_rule, overlap_rule, rest_rule, role_rule, roster, shifts, timeoff
from shiftplan.errors import AssignmentError

RULES = (role_rule.check, timeoff.check, overlap_rule.check, rest_rule.check, hours_rule.check)


def shifts_of(planner, name) -> list:
    found = [planner._shifts[sid] for sid, names in planner._assignments.items() if name in names]
    return sorted(found, key=shifts.order_key)


def problem(planner, shift_id, name):
    """The reason a placement would be refused, or None when it is allowed."""
    shift = shifts.get(planner, shift_id)
    roster.get(planner, name)
    current = planner._assignments[shift_id]
    if name in current:
        return "duplicate"
    if len(current) >= shift["needed"]:
        return "full"
    for rule in RULES:
        reason = rule(planner, shift, name)
        if reason:
            return reason
    return None


def assign(planner, shift_id, name) -> None:
    reason = problem(planner, shift_id, name)
    if reason:
        raise AssignmentError(reason, f"cannot put {name} on {shift_id}: {reason}")
    planner._assignments[shift_id].append(name)


def unassign(planner, shift_id, name) -> None:
    shifts.get(planner, shift_id)
    if name not in planner._assignments[shift_id]:
        raise KeyError(f"{name} is not on {shift_id}")
    planner._assignments[shift_id].remove(name)


def assigned(planner, shift_id) -> list:
    shifts.get(planner, shift_id)
    return list(planner._assignments[shift_id])


def schedule(planner, name) -> list:
    roster.get(planner, name)
    return [s["id"] for s in shifts_of(planner, name)]
