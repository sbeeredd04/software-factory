"""Display advisory build evidence from one cases.json, without taking action."""

import json
import re
import sys
from pathlib import Path

TEXT_FIELDS = ("run", "operation", "revision")
IDENTITY_FIELDS = {*TEXT_FIELDS, "attempt"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "duplicate JSON key")
        obj[key] = value
    return obj


def identity(record, extra):
    require(type(record) is dict and record.keys() == IDENTITY_FIELDS | {extra},
            "unexpected or missing record fields")
    parts = tuple(record[key] for key in TEXT_FIELDS)
    require(all(type(value) is str and value.strip() for value in parts),
            "invalid run, operation or revision")
    require(type(record["attempt"]) is int, "attempt must be an integer")
    return (*parts, record["attempt"])


def summarize(cases):
    require(type(cases) is list and cases, "expected an array of cases")
    result = {}
    requests = set()
    for case in cases:
        require(type(case) is dict and case.keys() == {"ticket", "jobs", "receipts", "label"},
                "unexpected or missing case fields")
        ticket = case["ticket"]
        require(type(ticket) is str and re.fullmatch(r"cell-[1-6]", ticket),
                "invalid ticket")
        require(ticket not in result, "duplicate ticket")
        require(type(case["label"]) is str and case["label"].strip(), "invalid label")
        require(type(case["jobs"]) is list and len(case["jobs"]) == 2,
                "expected two jobs")
        require(type(case["receipts"]) is list and case["receipts"],
                "expected a nonempty receipt list")

        # Indices refer to the original list in this ticket, including copies.
        reports = {}
        for index, receipt in enumerate(case["receipts"]):
            key = identity(receipt, "exit")
            code = receipt["exit"]
            require(type(code) is int and code in (0, 1), "invalid exit code")
            reports.setdefault(key, []).append((index, code))

        jobs = {}
        for job in case["jobs"]:
            key = identity(job, "job")
            name = job["job"]
            require(type(name) is str and re.fullmatch(r"[a-z][a-z0-9-]{0,20}", name),
                    "invalid job name")
            require(name not in jobs, "duplicate job name")
            require(key not in requests, "duplicate request identity")
            requests.add(key)
            matches = reports.get(key, [])
            exits = sorted({code for _, code in matches})
            status = {(): "pending", (0,): "passed", (1,): "failed", (0, 1): "conflict"}
            jobs[name] = {
                "receipt_indices_0based": [index for index, _ in matches],
                "distinct_exits": exits,
                "advisory_status": status[tuple(exits)],
            }
        result[ticket] = jobs
    return result


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 lookup.py cases.json")
    try:
        with Path(sys.argv[1]).open(encoding="utf-8") as source:
            evidence = summarize(json.load(source, object_pairs_hook=unique_object))
    except (OSError, ValueError, RecursionError) as error:
        print(f"Cannot summarize cases: {error}", file=sys.stderr)
        return 2
    print(json.dumps(evidence, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
