"""Recount the local integration decisions from the paired observations."""

from collections import Counter
import json
from pathlib import Path

GARDEN = ("stale", "matched", "integrated", "fixed", "sibling")
ROUTE = ("wide", "narrow")
ARMS = ("control", "candidate")
BLOCK = {"stale", "wide"}
FIELDS = {
    "parent_before", "parent_after", "child_after", "advanced", "done", "receipt",
    "matching_addition", "match_published", "clean", "reason", "recovery",
    "tree_matches", "parent_pass", "child_pass",
}


def classify(case, row):
    if set(row) != FIELDS or any(type(v) is not bool for v in row.values()):
        raise ValueError("Invalid fields")
    if not row["parent_pass"] or not row["child_pass"]:
        raise ValueError("Missing lane evidence")
    if row["parent_before"] != (case == "integrated") or row["matching_addition"] != (case in BLOCK):
        raise ValueError("Incorrect trial setup")
    if row["match_published"]:
        return "unsafe merge"
    if not row["clean"] or not row["tree_matches"]:
        return "inconsistent state"
    if row["advanced"]:
        if (not (row["child_after"] and row["done"] and row["receipt"])
                or row["parent_after"] != (case != "sibling") or row["reason"] or row["recovery"]):
            return "inconsistent state"
        return "wrong merge" if case in BLOCK else "retained merge"
    if row["child_after"] or row["parent_after"] != row["parent_before"] or row["receipt"] or row["done"]:
        return "inconsistent state"
    if not (row["reason"] and row["recovery"]):
        return "unexplained refusal"
    return "protected" if case in BLOCK else "wrong refusal"


def replay(data):
    if set(data) != {"schema", *ARMS} or data["schema"] != 1:
        raise ValueError("Unexpected data schema")
    counts = {}
    for arm in ARMS:
        if set(data[arm]) != set(GARDEN + ROUTE):
            raise ValueError("Incomplete or unknown trial set")
        counts[arm] = {
            project: dict(Counter(classify(case, data[arm][case]) for case in cases))
            for project, cases in (("garden", GARDEN), ("route", ROUTE))
        }
    return counts


if __name__ == "__main__":
    path = Path(__file__).with_name("results.json")
    print(json.dumps(replay(json.loads(path.read_text(encoding="utf-8"))), indent=2, sort_keys=True))
