"""Read-only review of a paired workflow trial. Input is evidence, never a command."""

from __future__ import annotations

import json
import re
import sys

from factory_cli.common import FactoryError

_COSTS = {"developer_seconds", "elapsed_ms", "tokens", "evidence_bytes"}
_ROLES = {"fresh", "handoff", "control"}
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise FactoryError("invalid_trial", message)


def _object(pairs: list) -> dict:
    result = dict(pairs)
    _require(len(pairs) == len(result), "Remove duplicate JSON keys.")
    return result


def _number(value: object, minimum: int = 0) -> bool:
    return type(value) is int and value >= minimum


def _identifier(value: object) -> bool:
    return isinstance(value, str) and bool(_ID.fullmatch(value))


def _ids(value: object) -> set[str]:
    _require(isinstance(value, list) and all(map(_identifier, value)) and len(value) == len(set(value)),
             "Use a list of distinct outcome IDs.")
    return set(value)


def _arm(row: dict, metric: str, available: int | set[str]) -> dict:
    fields = {"completed", "protected", metric}
    _require(isinstance(row, dict) and set(row) == fields, "Supply completed, protected and the selected metric per arm.")
    if isinstance(available, set):
        completed = _ids(row["completed"])
        _require(completed <= available, "A completed outcome is absent from this case's available list.")
        row = {**row, "completed": len(completed)}
    else:
        _require(_number(row["completed"]) and row["completed"] <= available, "Check the completed and available counts.")
    _require(_number(row[metric]), "Use a nonnegative integer for the metric in both arms.")
    _require(type(row["protected"]) is bool or row["protected"] is None, "Use true, false or null for protected.")
    return row


def evaluate(data: dict) -> dict:
    """Audit the declared pairs, without inferring independence, causality or permission."""
    fields = {"schema", "sources", "metric", "minimum_gain", "cases"}
    _require(isinstance(data, dict) and set(data) == fields and type(data["schema"]) is int and data["schema"] in (1, 2),
             "Use schema 1 (counts) or 2 (outcome IDs) and supply sources, metric, minimum_gain and cases.")
    named = data["schema"] == 2
    metric, minimum, sources = data["metric"], data["minimum_gain"], data["sources"]
    _require(isinstance(metric, str) and metric in _COSTS | {"completed"}, "Choose a supported trial metric.")
    _require(_number(minimum, 1), "Set a positive integer minimum_gain before comparison.")
    _require(isinstance(sources, list) and all(map(_identifier, sources)) and len(sources) == len(set(sources)),
             "Use distinct source IDs.")
    _require(isinstance(data["cases"], list), "Supply a list of matched cases.")
    seen = set(sources)
    by_role = {role: {"better": 0, "tied": 0, "worse": 0} for role in sorted(_ROLES)}
    losses, missing = [], []
    if len(sources) < 2:
        missing.append("insufficient_sources")
    before = after = fresh_gain = 0
    for pair in data["cases"]:
        _require(isinstance(pair, dict) and set(pair) == {"id", "role", "available", "before", "after"},
                 "Each pair needs id, role, available, before and after.")
        name, role, available = pair["id"], pair["role"], pair["available"]
        _require(_identifier(name) and name not in seen, "Case IDs must be distinct and separate from source tickets.")
        _require(isinstance(role, str) and role in _ROLES, "Use fresh, handoff or control as role.")
        if named:
            available = _ids(available)
            _require(bool(available), "Each pair needs at least one available outcome ID.")
        else:
            _require(_number(available, 1), "Each pair needs at least one available outcome.")
        seen.add(name)
        old = _arm(pair["before"], metric, available)
        new = _arm(pair["after"], metric, available)
        if new["protected"] is False:
            losses.append({"case": name, "reason": "protected_failure"})
        if old["protected"] is not True or new["protected"] is None:
            missing.append("unverified_protection:" + name)
        if named:
            dropped = set(pair["before"]["completed"]) - set(pair["after"]["completed"])
            if dropped:
                losses.append({"case": name, "reason": "lost_outcome", "missing": sorted(dropped)})
        elif new["completed"] < old["completed"]:
            losses.append({"case": name, "reason": "lost_outcome"})
        if metric in _COSTS and old["completed"] == new["completed"] == 0:
            missing.append("no_verified_output:" + name)
        before += old[metric]
        after += new[metric]
        gain = new[metric] - old[metric] if metric == "completed" else old[metric] - new[metric]
        direction = "better" if gain > 0 else "worse" if gain < 0 else "tied"
        by_role[role][direction] += 1
        if role == "fresh":
            fresh_gain += gain
        if metric in _COSTS and gain < 0:
            losses.append({"case": name, "reason": "higher_cost"})
    missing.extend("missing_" + role for role, counts in by_role.items() if not any(counts.values()))
    total = after - before if metric == "completed" else before - after
    if fresh_gain <= 0:
        missing.append("no_fresh_gain")
    if total < minimum:
        missing.append("below_minimum_gain")
    outcome = "reject" if losses else "hold" if missing else "review"
    return {
        "read_only": True, "decision": outcome, "adoption_authorized": False,
        "metric": metric, "before": before, "after": after, "gain": total, "fresh_gain": fresh_gain,
        "metric_by_role": by_role,
        "minimum_gain": minimum, "cases": len(data["cases"]), "losses": losses, "holds": missing,
        "next": {
            "reject": "Keep the baseline. Inspect the losing pairs before changing the proposal.",
            "hold": "Keep the baseline. Resolve gaps with new evidence under the original criterion.",
            "review": "Review independence, scope, noise and rollback with the owner before any adoption.",
        }[outcome],
    }


def evaluate_stdin() -> dict:
    if sys.stdin.isatty():
        raise FactoryError("invalid_trial", "Pipe a paired trial JSON document to improve --trial.")
    try:
        data = json.load(sys.stdin, object_pairs_hook=_object)
    except (ValueError, RecursionError):
        raise FactoryError("invalid_trial", "Provide one valid UTF-8 JSON trial on standard input.") from None
    return evaluate(data)
