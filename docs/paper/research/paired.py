"""Recompute the H58 and H64 matched comparisons from paired.json.

Each pair is one request within one experiment. Each cell counts requests.
For a binary event the difference is P(sstack only) minus P(other only).
For rework, negative means sstack reworked fewer requests. H58 after review
includes requests that needed no rework. H64 has no second delivery.

The two-sided exact McNemar test doubles the smaller binomial tail conditional
on discordance. For a conservative 95% interval on the difference, construct
two 97.5% Clopper-Pearson intervals on the two discordant cell probabilities
out of all pairs. Bonferroni gives at least 95% simultaneous coverage, even
though the two counts are dependent. Subtract opposite endpoints. This
interval need not agree with inversion of the conditional test.

These are exploratory, per-comparison calculations. They assume independent,
identically distributed request pairs within a comparison. Repeated projects,
reuse in development and the same requests in both experiments limit that
interpretation. No correction across outcomes, comparisons or subsets.
"""

from __future__ import annotations

import argparse
import json
from math import comb
from pathlib import Path


CELLS = ["both", "sstack_only", "other_only", "neither"]
SPLITS = {"development": 18, "held_out": 6}
STUDIES = {
    "H58": ("openings", ("pstack", "plain", "bmad"),
            {"first": "r1", "after": "r2", "rework": "reworked", "stopped": "waited"}),
    "H64": ("no-adviser", ("pstack", "plain", "bmad", "lines"),
            {"first": "r1", "stopped": "stopped"}),
}
EXCLUDED = {"test_readme_states_the_limit", "test_readme_states_the_current_rate"}


def require(valid: bool, message: str) -> None:
    if not valid:
        raise ValueError(message)


def load(path: Path) -> object:
    def unique(pairs: list) -> dict:
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate key")
        return obj

    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    except (OSError, ValueError) as exc:
        raise ValueError("cannot read valid input JSON") from exc


def extract(root: Path) -> dict:
    """Read local rows. Only fixed labels and matched counts leave this function."""
    data = {"schema": 1, "cells": CELLS}
    previous = None
    for study, (folder, comparators, outcomes) in STUDIES.items():
        rows = load(root / folder / f"{study.lower()}-rows.json")
        groups = {arm: {} for arm in ("sstack", *comparators)}
        require(isinstance(rows, list) and len(rows) == 24 * len(groups), f"{study} wrong row count")
        for i, r in enumerate(rows, 1):
            where = f"{study} row {i}"
            require(isinstance(r, dict) and r.get("arm") in tuple(groups), f"{where} invalid arm")
            group = groups[r["arm"]]
            task = r.get("task")
            require(isinstance(task, str) and task.strip() and task not in group, f"{where} missing or duplicate task")
            require(r.get("set") in ("vague", "vague2", "vague3", "vague4"), f"{where} unknown set")
            require(all(type(r.get(k)) is bool for k in outcomes.values()), f"{where} invalid outcome")
            for key in (("r1", "r2") if study == "H58" else ("r1",)):
                failed = r.get(key + "_failed")
                require(isinstance(failed, list) and all(isinstance(x, str) and x.strip() for x in failed),
                        f"{where} invalid failure list")
                require(r[key] == (not (set(failed) - EXCLUDED)), f"{where} inconsistent grade")
            if study == "H58":
                wrong = r.get("wrong_at_the_read")
                require(isinstance(wrong, list) and bool(wrong) == r["reworked"], f"{where} inconsistent rework")
                require(r["reworked"] or r["r1"] == r["r2"], f"{where} grade changed without rework")
            group[task] = r
        left = groups["sstack"]
        tasks = {t: r["set"] for t, r in left.items()}
        require(all(sum(v == label for v in tasks.values()) == 6 for label in ("vague", "vague2", "vague3", "vague4")),
                f"{study} expected four sets of six")
        require(previous is None or previous == tasks, "requests or splits differ across experiments")
        previous = tasks
        data[study] = {}
        for other in comparators:
            right = groups[other]
            require({t: r["set"] for t, r in right.items()} == tasks, f"{study} unmatched requests")
            data[study][other] = {}
            for event, key in outcomes.items():
                counts = {split: [0] * 4 for split in SPLITS}
                for t, label in tasks.items():
                    split = "held_out" if label == "vague4" else "development"
                    index = 2 * int(not left[t][key]) + int(not right[t][key])
                    counts[split][index] += 1
                data[study][other][event] = counts
    return data


def lower(k: int, n: int) -> float:
    """Lower endpoint of a two-sided 97.5% exact binomial interval."""
    if not k:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        p = (lo + hi) / 2
        tail = sum(comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1))
        if tail < 0.05 / 4:
            lo = p
        else:
            hi = p
    return lo


def compare(counts: list[int]) -> tuple[float, float, float, float]:
    _, a, b, _ = counts
    n, m = sum(counts), a + b
    p = min(1.0, 2 * sum(comb(m, i) for i in range(min(a, b) + 1)) / 2**m)
    low = lower(a, n) - (1 - lower(n - b, n))
    high = (1 - lower(n - a, n)) - lower(b, n)
    return (a - b) / n, low, high, p


def table(data: dict) -> str:
    require(isinstance(data, dict) and data.get("schema") == 1 and data.get("cells") == CELLS, "invalid table schema")
    lines = ["study other event subset n both sstack_only other_only neither sstack other_count delta_pp low95_pp high95_pp p"]
    for study, (_, comparators, outcomes) in STUDIES.items():
        for event in outcomes:
            for other in comparators:
                parts = data[study][other][event]
                for split, n in SPLITS.items():
                    row = parts[split]
                    require(isinstance(row, list) and len(row) == 4 and all(type(x) is int and x >= 0 for x in row)
                            and sum(row) == n, f"{study} invalid matched counts")
                total = [sum(pair) for pair in zip(*(parts[split] for split in SPLITS))]
                for split in ("all", *SPLITS):
                    counts = total if split == "all" else parts[split]
                    both, a, b, _ = counts
                    delta, low, high, p = compare(counts)
                    numbers = " ".join(map(str, [sum(counts), *counts, both + a, both + b]))
                    lines.append(f"{study} {other} {event} {split} {numbers} {100*delta:.1f} {100*low:.1f} {100*high:.1f} {p:.9g}")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--extract", type=Path, metavar="EXPERIMENTS", help="print public counts from local experiment rows")
    opts.add_argument("--check", type=Path, metavar="EXPERIMENTS", help="verify public counts against local experiment rows")
    args = parser.parse_args()
    try:
        if args.extract:
            print(json.dumps(extract(args.extract), sort_keys=True, indent=2))
        else:
            public = load(Path(__file__).with_suffix(".json"))
            if args.check:
                require(public == extract(args.check), "published counts differ from saved rows")
            print(table(public))
    except (ValueError, KeyError, TypeError, IndexError) as error:
        parser.error(str(error) if isinstance(error, ValueError) else "malformed aggregate table")
