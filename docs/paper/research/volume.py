"""Offline scheduling study. Reproduce with Python 3.11+ from the repository root.

    python3 -B docs/paper/research/volume.py > docs/paper/research/volume.json

The actual feature selector sees only ready jobs. This simulator supplies DAG
readiness, aliases for one alternative order, a worker cap and round boundaries.
All jobs last one round. All declared paths are exact flat names. An identical
file or data name forbids sharing a round, including two readers as in AD-17.
No model, worker, tool, test or network operation is launched by the simulator.
"""

from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from itertools import combinations
import json
from math import ceil
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "plugins" / "factory"))
from factory_cli import feature_select  # noqa: E402

SIZES = (25, 100, 250)
WORKERS = (4, 8, 16)
FAMILIES = {
    "wide": "All ready, one private file each.",
    "shards": "Same DAG as wide. Data resource j modulo 8, alternating reader and writer every eight jobs.",
    "tail": "Stages of 25. Each contains 20 single jobs then a five-job chain, all with private files.",
    "file": "Same DAG as tail. First eight single jobs per stage share one file.",
    "data": "Stages of 25. Seven single jobs share one data name, then nine independent two-job chains.",
    "chain": "Every job after the first waits for its predecessor. Files are private.",
}
STAGED = {"tail", "file", "data"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def workload(kind, n):
    """Return the predecessor sets, declared footprints and strict barrier stages."""
    after = {j: set() for j in range(n)}
    features = {j: dict(status="pending", files=[f"private-{j}.py"], reads=[], writes=[], tests=[])
                for j in after}
    width = 25 if kind in STAGED else n
    stages = [range(start, start + width) for start in range(0, n, width)]
    for s, stage in enumerate(stages):
        for i, j in enumerate(stage):
            if s:
                after[j].update(stages[s - 1])
            if kind == "chain" and j:
                after[j].add(j - 1)
            if kind in {"tail", "file"} and i > 20:
                after[j].add(j - 1)
            if kind == "data" and i >= 16:
                after[j].add(j - 9)
            if kind == "file" and i < 8:
                features[j]["files"] = [f"shared-{s}.py"]
            if kind == "data" and i < 7:
                features[j]["reads" if i % 2 else "writes"] = [f"shared-{s}"]
            if kind == "shards":
                features[j]["reads" if (j // 8) % 2 else "writes"] = [f"shard-{j % 8}"]
    return after, features, stages


def resources(features):
    """An independent literal-name oracle. File and data namespaces are separate."""
    return {j: {("file", path) for path in f["files"]} |
               {("data", path) for path in f["reads"] + f["writes"]} for j, f in features.items()}


def conflicts(jobs, names):
    by_resource = defaultdict(list)
    for j in jobs:
        for name in names[j]:
            by_resource[name].append(j)
    return {frozenset(pair) for owners in by_resource.values() for pair in combinations(owners, 2)}


def bounds(after, stages, names, workers):
    """Capacity, longest chain and largest single-resource load are each necessary.
    Take the maximum per stage and sum, since every stage is behind a strict barrier.
    """
    depth, loads, lower = {}, [], 0
    for s, stage in enumerate(stages):
        if s:
            require(all(set(stages[s - 1]) <= after[j] for j in stage), "missing barrier")
        for j in stage:  # All predecessor IDs are smaller by construction.
            depth[j] = 1 + max((depth[p] for p in after[j]), default=0)
        loads.append(max(Counter(r for j in stage for r in names[j]).values()))
        height = max(depth[j] for j in stage) - min(depth[j] for j in stage) + 1
        lower += max(ceil(len(stage) / workers), height, loads[-1])
    return dict(capacity=ceil(len(after) / workers), critical_path=max(depth.values()),
                max_resource_load=max(loads), barrier_lower_bound=lower)


def priority(after, order):
    """Descending number of jobs on a longest path starting here. Ties keep ascending ID."""
    height = {j: 1 for j in after}
    if order == "path_first":
        for j in reversed(tuple(TopologicalSorter(after).static_order())):
            for parent in after[j]:
                height[parent] = max(height[parent], 1 + height[j])
    return {j: f"p{rank:04d}" for rank, j in enumerate(sorted(after, key=lambda j: (-height[j], j)))}


def schedule(after, features, names, workers, order):
    alias = priority(after, order)
    job = {value: key for key, value in alias.items()}
    completed, rounds, pairs, peak = set(), [], 0, 0
    while len(completed) < len(after):
        ready = [j for j in after if j not in completed and after[j] <= completed]
        peak = max(peak, len(ready))
        result = feature_select.parallel({alias[j]: features[j] for j in ready})
        reported = {frozenset((job[c["a"]], job[c["b"]])) for c in result["conflicts"]}
        expected = conflicts(ready, names)
        require(reported == expected and not result["unmapped"], "incorrect map of eligible conflicts")
        pairs += len(expected)  # A pair can remain ready for several rounds.
        chosen = [job[label] for label in result["group"][:workers]]
        require(chosen and set(chosen) <= set(ready), "no legal progress")
        rounds.append(chosen)
        completed.update(chosen)
    return rounds, pairs, peak


def validate(plan, after, names, cap, lower):
    """Inspect a completed schedule from scratch. No selector, aliases, or ready sets."""
    require(len(plan) >= lower, "violated lower bound")
    require(all(0 < len(batch) <= cap for batch in plan), "worker capacity")
    flat = [j for batch in plan for j in batch]
    require(sorted(flat) == sorted(after), "omission, duplicate or unknown job")
    when = {j: t for t, batch in enumerate(plan) for j in batch}
    require(all(when[p] < when[j] for j, parents in after.items() for p in parents), "dependency inversion")
    for batch in plan:
        occupied = set()
        for j in batch:
            require(occupied.isdisjoint(names[j]), "concurrent resource use")
            occupied.update(names[j])


def negative_controls():
    """Each malformed schedule must fail for the specified reason."""
    after, names = {0: set(), 1: {0}, 2: set()}, {0: {"f"}, 1: {"g"}, 2: {"f"}}
    checks = [
        ([[0, 2], [1]], 2, "concurrent resource use"),
        ([[1], [0], [2]], 2, "dependency inversion"),
        ([[0], [1, 2]], 1, "worker capacity"),
        ([[0], [1]], 2, "omission, duplicate or unknown job"),
        ([[0], [1], [2], [2]], 2, "omission, duplicate or unknown job"),
    ]
    for plan, workers, reason in checks:
        try:
            validate(plan, after, names, workers, 1)
        except ValueError as exc:
            require(str(exc) == reason, "wrong rejection")
        else:
            raise ValueError("missed negative control")
    return len(checks)


def experiment():
    rows, totals, comparison = [], Counter(), Counter()
    for n in SIZES:
        for kind in FAMILIES:
            after, features, stages = workload(kind, n)
            names = resources(features)
            serial = [[j] for j in TopologicalSorter(after).static_order()]
            for workers in WORKERS:
                bound = bounds(after, stages, names, workers)
                lower = bound["barrier_lower_bound"]
                validate(serial, after, names, 1, lower)
                row = dict(jobs=n, workers=workers, family=kind, serial_rounds=len(serial), **bound)
                for order in ("id", "path_first"):
                    plan, pairs, peak = schedule(after, features, names, workers, order)
                    validate(plan, after, names, workers, lower)
                    rounds = len(plan)
                    row[order] = dict(rounds=rounds, useful_occupancy=round(n / (workers * rounds), 6),
                                      serial_over_parallel=round(n / rounds, 6), peak_ready=peak,
                                      ready_conflict_pair_rounds=pairs)
                    totals["selector_calls"] += rounds
                    totals["parallel_schedules"] += 1
                    totals["jobs_in_parallel_schedules"] += n
                    totals["ready_conflict_pair_rounds"] += pairs
                    totals[order + "_at_lower_bound"] += rounds == lower
                delta = row["path_first"]["rounds"] - row["id"]["rounds"]
                comparison["faster" if delta < 0 else "slower" if delta > 0 else "equal"] += 1
                rows.append(row)
    return dict(schema=1, families=FAMILIES, cases=rows, path_first_vs_id=comparison, totals=totals,
                negative_controls_rejected=negative_controls(),
                measures="Deterministic unit-job rounds. Occupancy = jobs / (workers times rounds). "
                         "Every serial plan uses one worker. A conflict pair counts once per ready round. "
                         "Path-first orders by descending longest remaining path, then ascending ID.")


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
