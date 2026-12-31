"""Recount paired runs and the recorded fields of two scripted status histories."""

import json
from collections import Counter
from itertools import permutations, product
from pathlib import Path
from statistics import median

ORDERS = {
    "python": ["AB", "BA"] * 3,
    "prototype": ["PIRF", "IFPR", "FRIP", "RPFI"] * 2,
    "reads": ["".join(p) for p in permutations("SWI")],
}
CASES = {
    "python": "literal-12 literal-2048 glob-512 glob-2048 tree-384 leading-192 bracket-256".split(),
    "prototype": ("literal-12 literal-256 literal-1024 literal-2048 tree-384 glob-128 "
                  "glob-512 leading-192 shared-96 bracket-256 limit-2049").split(),
    "reads": [f"{n}-{k}" for n, k in product((32, 256, 2048), (1, 8, 24))],
}
ROLES = {
    "queued": "github ci_queued", "running": "github ci_running",
    "review": "reviewer review_required", "approved_running": "github ci_running",
    "missing": "agent check_missing", "unreadable": "agent check_unverified",
    "red": "agent pr_red", "requested": "agent pr_review", "conflict": "agent pr_behind",
    "green": "agent pr_green", "read_error": "agent review_unverified",
    "new_review": "reviewer review_required", "merged": "agent pr_merged",
}


def rows(name):
    lines = Path(__file__).with_name(name + ".jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def timings(study, arms, pairs):
    data = rows(study)
    assert Counter(r["case"] for r in data) == Counter(CASES[study])
    wins = Counter()
    print(study, *arms, *(f"{a}/{b}" for a, b in pairs))
    for case in CASES[study]:
        row, = (r for r in data if r["case"] == case)
        assert all(len(row[key]) == 64 for key in ("map_digest", "digest"))
        assert Counter(block[0] for block in row["ns"]) == Counter(ORDERS[study])
        runs = [dict(zip(order, values, strict=True)) for order, *values in row["ns"]]
        assert all(ns > 0 for run in runs for ns in run.values())
        if study == "prototype":
            fallback = case in ("bracket-256", "limit-2049")
            assert row["fallbacks"] == ({"I": 8, "R": 8} if fallback else {})
        extra = ""
        if study == "reads":
            n, k = case.split("-")
            assert row["processes"] == 6 * (int(k) + 2) and row["matched_and_unchanged"] == 18
            extra = "bytes " + " ".join(str(row["bytes"][m]) for m in ("separate", "whole", "selective"))
            if k != "1":
                for run in runs:
                    wins["separate"] += run["I"] < run["S"]
                    wins[n] += run["I"] < run["W"]
        values = [median(r[a] for r in runs) / 1e6 for a in arms]
        values.extend(median(r[a] / r[b] for r in runs) for a, b in pairs)
        print(case, *(f"{v:.2f}" for v in values), extra)
    if study == "reads":
        print("processes", sum(row["processes"] for row in data))
        print("multi-ID wins vs serial, then vs whole by map size", dict(wins))


def handoff():
    data = rows("handoff")
    assert [(r["history"], r["case"]) for r in data] == list(product(("authority", "wait"), ROLES))
    for version in ("before", "after"):
        complete = 0
        sizes = []
        for row in data:
            answer, case = row[version], row["case"]
            sizes.append(answer["size"])
            held = row["history"] == "authority" and case != "merged"
            ready = case in ("red", "requested", "conflict", "merged") or (case == "green" and not held)
            assert answer["selected"] == ready
            expected = "director merge_authority" if held and case == "green" else ROLES[case]
            if answer["reason"] is None:
                assert answer["next"] is None and answer["owner"] is None
                continue
            assert [answer["owner"], answer["reason"]] == expected.split()
            assert answer["next"].startswith("Pull request 7 ") and answer["hold_marker"] == held
            complete += 1
        print(version, f"{complete}/{len(data)}", "bytes", sum(sizes), "median", median(sizes))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    timings("python", "AB", ["AB"])
    timings("prototype", "PFRI", ["PI", "FI", "RI"])
    timings("reads", "SWI", ["SI", "WI"])
    handoff()
