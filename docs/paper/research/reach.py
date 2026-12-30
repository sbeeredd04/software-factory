"""Delete individual read declarations in two cyclic maps. Run on Python 3.11+.

    python3 -B docs/paper/research/reach.py | diff -u docs/paper/research/reach.json -

Only the local selector runs. No project, commands from the map or network are needed.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from itertools import combinations, product
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "plugins" / "factory"))
from factory_cli import feature_select  # noqa: E402

STAGES = 16
FILE = "checkpoint-0.py"


def entry(name, status="shipped", tested=True):
    return dict(files=[f"{name}.py"], reads=[], writes=[], status=status,
                tests=[f"check-{name}"] if tested else [])


def fixture(n, routes):
    """Each two-edge route has its own data names. No match can cross directories."""
    features, reads = {}, {}
    for i in range(n):
        for name in (f"checkpoint-{i}", f"writer-{i}", f"side-{i}"):
            features[name] = entry(name)
        features[f"writer-{i}"]["writes"].append(f"private-{i}")
        features[f"side-{i}"]["reads"].append(f"private-{i}")
        for r in range(routes):
            relay = f"relay-{i}-{r}"
            status = ("verified", "pending", "in_progress", "blocked")[(i + r) % 4]
            features[relay] = entry(relay, status, tested=status != "verified")

    for i, r, leg in product(range(n), range(routes), range(2)):
        path = (f"checkpoint-{i}", f"relay-{i}-{r}", f"checkpoint-{(i + 1) % n}")
        directory = f"channel-{i}-{r}-{leg}/"
        output = directory + "day.csv"
        features[path[leg]]["writes"].append(output)
        if r == leg == 0:
            features[f"writer-{i}"]["writes"].append(output)
        # Test literal, directory and glob reads of concrete outputs.
        mode = (i + 4 * r + 8 * leg) % 16
        pattern = directory if mode % 2 else output
        if mode == 0:
            pattern = directory + "*.csv"
        reads[i, r, leg] = path[leg + 1], pattern
    return features, reads


def expected(n, routes, missing):
    """Find the first cut directly from route coordinates, without matching any strings."""
    broken = {(i, r) for i, r, _ in missing}
    last = next((i for i in range(n) if all((i, r) in broken for r in range(routes))), n - 1)
    run = {f"checkpoint-{i}" for i in range(last + 1)} | {"writer-0"}
    skip = {f"relay-{i}-{r}" for i in range(last + 1) for r in range(routes)
            if (i, r, 0) not in missing}
    return run, skip


def check(base, reads, n, routes, missing):
    features = {key: dict(value, reads=value["reads"].copy()) for key, value in base.items()}
    for edge, (reader, pattern) in reads.items():
        if edge not in missing:
            features[reader]["reads"].append(pattern)
    result = feature_select.select(features, [FILE])
    run, skip = expected(n, routes, missing)
    kinds = dict.fromkeys(run | skip, "read")
    kinds.update({"checkpoint-0": "file", "writer-0": "co_write"})
    if (result["selected"] != sorted(run)
            or result["tests"] != [dict(feature=f, command=f"check-{f}") for f in sorted(run)]
            or result["skipped"] != [dict(feature=f, status=features[f]["status"], tests=len(features[f]["tests"]))
                                     for f in sorted(skip)]
            or {f: reason["kind"] for f, reason in result["reasons"].items()} != kinds):
        raise ValueError(f"selection disagrees with ring model at {n=}, {routes=}, {missing=}")
    # The root and its direct co-writer are controls, outside the n - 1 downstream checks.
    return n + 1 - len(result["tests"]), len(result["skipped"])


def summarize(hist, n):
    cases = hist.total()
    return dict(maps=cases, maps_losing_checks=cases - hist[0], downstream_opportunities=cases * (n - 1),
                lost_checks=sum(loss * count for loss, count in hist.items()), largest_loss=max(hist))


def predicted(n, routes, k, j):
    """Count deletion sets of size k that disconnect checkpoint j. Applies to k and routes in {1,2}."""
    if routes == 1:
        return comb(2 * n, k) - comb(2 * (n - j), k)
    return 0 if k == 1 else 4 * j


def sweep(n, routes):
    base, reads = fixture(n, routes)
    loss, skips = check(base, reads, n, routes, ())
    data = dict(features=len(base), mutable_reads=len(reads),
                intact=dict(downstream_checks=n - 1 - loss, skipped=skips, selected_checks=n + 1 - loss))
    paired_inputs = Counter()
    input_pairs = {((i, 0, 0), (i, 1, 0)) for i in range(n)}
    for k, label in ((1, "single"), (2, "pair")):
        hist = Counter()
        for missing in combinations(reads, k):
            lost, _ = check(base, reads, n, routes, missing)
            hist[lost] += 1
            if missing in input_pairs:
                paired_inputs[lost] += 1

        # Check the entire loss distribution against independent counting identities.
        if hist.total() != comb(2 * n * routes, k):
            raise ValueError("incomplete enumeration")
        for j in range(1, n):
            disconnected = sum(count for lost, count in hist.items() if lost >= n - j)
            if disconnected != predicted(n, routes, k, j):
                raise ValueError(f"unexpected count at {n=}, {routes=}, {k=}, {j=}")
        data[label] = summarize(hist, n)
    if routes == 2:
        if paired_inputs != Counter(range(n)):
            raise ValueError("expected one loss of each size for simultaneous input deletions")
        data["pair_both_inputs_of_one_stage"] = summarize(paired_inputs, n)
    return data


def study():
    return dict(schema=1, stages=STAGES, changed=FILE,
                one_route=sweep(STAGES, 1), two_routes=sweep(STAGES, 2))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2))
