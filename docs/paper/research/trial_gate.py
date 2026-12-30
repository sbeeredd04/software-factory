"""Exhaust a fixed synthetic slice of the paired improvement decision rule."""

from __future__ import annotations

from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "plugins" / "factory"))
from factory_cli.improvement_trial import evaluate  # noqa: E402

METRICS = ("completed", "developer_seconds", "elapsed_ms", "tokens", "evidence_bytes")
GAINS = (-1, 0, 1, 2)
PROTECTION = (True, False, None)
# Counted by hand at threshold two, independently of the evaluator.
ELIGIBLE = {(1, 1), (1, 2), (2, 0), (2, 1), (2, 2)}


def trial(metric, fresh, handoff, old, new, control, sources, lost):
    cases = []
    for role, gain in (("fresh", fresh), ("handoff", handoff), ("control", 0)):
        if role == "control" and not control:
            continue
        before = {"completed": 1, "protected": old if role == "fresh" else True}
        after = {"completed": 1, "protected": new if role == "fresh" else True}
        if metric == "completed":
            after["completed"] += gain
        else:
            before[metric], after[metric] = 2, 2 - gain
            if role == "handoff" and lost:
                after["completed"] = 0
        cases.append(dict(id=role, role=role, available=3, before=before, after=after))
    return dict(schema=1, sources=["source1", "source2"][:sources],
                metric=metric, minimum_gain=2, cases=cases)


def expected(fresh, handoff, old, new, control, sources, lost):
    if min(fresh, handoff) < 0 or lost or new is False:
        return "reject"
    if sources == 2 and control and old is True and new is True and (fresh, handoff) in ELIGIBLE:
        return "review"
    return "hold"


def experiment():
    totals = Counter()
    mismatches = authorized = 0
    by_metric = {}
    for metric in METRICS:
        counts = Counter()
        losses = (False,) if metric == "completed" else (False, True)
        for point in product(GAINS, GAINS, PROTECTION, PROTECTION, (False, True), (1, 2), losses):
            result = evaluate(trial(metric, *point))
            observed = (result["decision"], result["gain"], result["fresh_gain"])
            prediction = (expected(*point), point[0] + point[1], point[0])
            mismatches += int(observed != prediction or result["read_only"] is not True)
            authorized += int(result["adoption_authorized"] is not False)
            counts[result["decision"]] += 1
        by_metric[metric] = dict(counts, trials=sum(counts.values()))
        totals.update(counts)
    return {
        "design": "synthetic finite grid", "minimum_gain": 2, "by_metric": by_metric,
        "totals": dict(totals, trials=sum(totals.values()), mismatches=mismatches, adoption_authorized=authorized),
    }


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))
