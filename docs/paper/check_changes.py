"""Recount changes in hidden checks from the saved lab/experiments rows.

Pass counts cover every delivery. The remaining counts cover only actual
reworks. A check is counted once per run, even on repeated tasks. A swap
clears at least one failure and introduces another in the same run. It
counts as a partial fix. The saved rows do not give a count of all checks.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

# H39 and H51 excluded two checks of a README the grader did not copy.
EXCLUDED = {"test_readme_states_the_limit", "test_readme_states_the_current_rate"}
SERIES = {
    "H58": ("openings", ("plain", "sstack", "pstack", "bmad")),
    "H60": ("short-report", ("now", "short")),
    "H62": ("said-once", ("once",)),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def unique_object(pairs: list[tuple]) -> dict:
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def load(root: Path, folder: str, series: str, expected: int) -> list[dict]:
    try:
        path = root / folder / f"{series.lower()}-rows.json"
        rows = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError) as error:
        raise ValueError(f"{series} could not read valid JSON") from error
    require(isinstance(rows, list) and len(rows) == expected, f"{series} expected {expected} rows")
    require(all(isinstance(r, dict) for r in rows), f"{series} expected row objects")
    return rows


def name(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def grade(row: dict, failed: str, passed: str, where: str) -> set[str]:
    require(isinstance(row, dict), f"{where} missing grade")
    checks = row.get(failed)
    require(isinstance(checks, list) and all(map(name, checks)), f"{where} invalid {failed}")
    require(len(set(checks)) == len(checks), f"{where} duplicate check in {failed}")
    require(row.get(passed) is (not (set(checks) - EXCLUDED)), f"{where} inconsistent {passed}")
    return set(checks)


def comparison(row: dict, where: str, arm: str | None) -> tuple[set[str], set[str], bool]:
    if arm is not None:  # H51 reworked each struck run twice from the same starting tree.
        before = grade(row, "failed_before", "pass_before", where)
        strikes = row.get("strikes")
        require(isinstance(strikes, list) and all(
            isinstance(pair, list) and len(pair) == 2 and type(pair[0]) is int and name(pair[1])
            for pair in strikes
        ), f"{where} invalid strikes")
        require(all((key in row) == bool(strikes) for key in ("read", "again")), f"{where} unpaired rework")
        after = grade(row[arm], "failed", "pass", f"{where} {arm}") if strikes else before
        return before, after, bool(strikes)

    before = grade(row, "r1_failed", "r1", where)
    after = grade(row, "r2_failed", "r2", where)
    wrong = row.get("wrong_at_the_read")
    require(isinstance(wrong, list) and all(map(name, wrong)), f"{where} invalid correction list")
    require(row.get("reworked") is bool(wrong), f"{where} inconsistent rework flag")
    require(bool(wrong) or before == after, f"{where} changed without rework")
    return before, after, bool(wrong)


def count(rows: list[dict], series: str, arm: str | None = None) -> dict:
    deliveries = dict(total=len(rows), passed_before=0, passed_after=0)
    runs = dict(total=0, full_fix=0, partial_fix=0, no_fix=0, kept_pass=0, lost_pass=0,
                with_new_failure=0, swaps=0, unchanged=0)
    checks = dict(failed_before=0, cleared=0, new=0, failed_after=0, excluded_before=0, excluded_after=0)
    for index, row in enumerate(rows, 1):
        first, second, reworked = comparison(row, f"{series} row {index}", arm)
        before, after = first - EXCLUDED, second - EXCLUDED
        deliveries["passed_before"] += not before
        deliveries["passed_after"] += not after
        if not reworked:
            continue
        cleared, new = before - after, after - before
        if not before:
            outcome = "lost_pass" if after else "kept_pass"
        elif not after:
            outcome = "full_fix"
        else:
            outcome = "partial_fix" if cleared else "no_fix"
        runs["total"] += 1
        runs[outcome] += 1
        runs["with_new_failure"] += bool(new)
        runs["swaps"] += bool(cleared and new)
        runs["unchanged"] += before == after
        checks["failed_before"] += len(before)
        checks["cleared"] += len(cleared)
        checks["new"] += len(new)
        checks["failed_after"] += len(after)
        checks["excluded_before"] += len(first & EXCLUDED)
        checks["excluded_after"] += len(second & EXCLUDED)
    return {"deliveries": deliveries, "reworks": runs, "checks_in_reworks": checks}


def report(root: Path) -> dict:
    rows = load(root, "read-back", "H51", 72)
    require(all(name(r.get("run")) for r in rows) and len({r["run"] for r in rows}) == 72,
            "H51 missing or duplicate run")
    results = {"H51": {arm: count(rows, "H51", arm) for arm in ("read", "again")}}
    for series, (folder, arms) in SERIES.items():
        rows = load(root, folder, series, 24 * len(arms))
        require(all(name(r.get("task")) and r.get("arm") in arms for r in rows), f"{series} invalid task or arm")
        tasks = {r["task"] for r in rows}
        require(len(tasks) == 24 and len({(r["arm"], r["task"]) for r in rows}) == len(rows),
                f"{series} expected the same 24 distinct tasks in every arm")
        results[series] = count(rows, series)
        if series == "H58":
            results[series]["by_arm"] = {
                arm: count([r for r in rows if r["arm"] == arm], series) for arm in arms
            }
    return {"schema": 1, **results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiments", type=Path, help="directory containing the saved experiment folders")
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.experiments), indent=2))
    except ValueError as exc:
        parser.error(str(exc))
