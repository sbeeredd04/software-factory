"""Reproduce schedules.json with Python 3.11 or newer.

    python3 -B docs/paper/research/schedules.py > docs/paper/research/schedules.json

Every labelled five-vertex graph occurs once. All work starts ready. A task
takes one round and any number of mutually compatible tasks can run at once.
Each round ends before the next starts. There are no arrivals, dependencies
or setup costs. This simulator measures rounds, not elapsed project time.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "plugins" / "factory"))
from factory_cli import feature_select  # noqa: E402

TASKS = "abcde"
EDGES = tuple(combinations(TASKS, 2))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def chromatic_number(edges: list[tuple[str, str]]) -> int:
    """Try every assignment for each smaller palette. A colour is a round."""
    for k in range(1, len(TASKS) + 1):
        for assignment in product(range(k), repeat=len(TASKS)):
            colour = dict(zip(TASKS, assignment))
            if all(colour[a] != colour[b] for a, b in edges):
                return k
    raise ValueError("no colouring found")


def largest_group(edges: list[tuple[str, str]]) -> int:
    """Independently check the best possible first round by subset size."""
    for size in range(len(TASKS), 0, -1):
        for group in combinations(TASKS, size):
            if all(a not in group or b not in group for a, b in edges):
                return size
    raise ValueError("no independent group found")


def minimum_degree(pending: set[str], edges: list[tuple[str, str]]) -> list[str]:
    """Simulated alternative. Recompute degrees after every choice in a round."""
    neighbours = {v: set() for v in pending}
    for a, b in edges:
        neighbours[a].add(b)
        neighbours[b].add(a)
    eligible = pending.copy()
    group = []
    while eligible:
        v = min(eligible, key=lambda x: (len(neighbours[x] & eligible), x))
        group.append(v)
        eligible.remove(v)
        eligible -= neighbours[v]  # These neighbours return next round.
    return group


def schedule(edges: list[tuple[str, str]], by_degree: bool) -> list[str]:
    # Each task owns a private file. Each edge adds one distinct shared file.
    features = {v: dict(status="pending", files=[f"{v}.py"], reads=[], writes=[], tests=[]) for v in TASKS}
    for a, b in edges:
        for v in (a, b):
            features[v]["files"].append(f"shared-{a}-{b}.py")
    rounds = []
    while features:
        selection = feature_select.parallel(features)
        pending = set(features)
        observed = [(c["a"], c["b"]) for c in selection["conflicts"]]
        remaining = {(a, b) for a, b in edges if a in pending and b in pending}
        require(set(observed) == remaining and not selection["unmapped"], "unexpected conflict map")
        group = minimum_degree(pending, observed) if by_degree else selection["group"]
        chosen = set(group)
        require(0 < len(chosen) == len(group) and chosen <= pending, "invalid group")
        require(all(a not in chosen or b not in chosen for a, b in remaining), "conflicting pair")
        blocked = {v for edge in remaining if chosen.intersection(edge) for v in edge}
        require(chosen | blocked == pending, "group is not maximal")
        rounds.append("".join(group))
        for v in chosen:
            del features[v]
    return rounds


def experiment() -> dict:
    totals = Counter()
    maximum_openings = Counter()
    gaps = {"id_order": Counter(), "minimum_degree": Counter()}
    outcomes = Counter()
    first = {k: Counter() for k in ("larger", "equal", "smaller")}
    examples = {}
    for mask in range(1 << len(EDGES)):
        edges = [edge for i, edge in enumerate(EDGES) if mask & (1 << i)]
        optimum = chromatic_number(edges)
        largest = largest_group(edges)
        ordinary = schedule(edges, False)
        alternative = schedule(edges, True)
        totals["optimum"] += optimum
        for key, plan in (("id_order", ordinary), ("minimum_degree", alternative)):
            require(len(plan) >= optimum, "schedule contradicts exhaustive colouring")
            maximum_openings[key] += len(plan[0]) == largest
            totals[key] += len(plan)
            gaps[key][len(plan) - optimum] += 1

        delta = len(alternative) - len(ordinary)
        result = "faster" if delta < 0 else "slower" if delta > 0 else "tied"
        size = len(alternative[0]) - len(ordinary[0])
        opening = "larger" if size > 0 else "smaller" if size < 0 else "equal"
        outcomes[result] += 1
        first[opening][result] += 1
        if size > 0 and result not in examples:
            examples[result] = dict(edges=["".join(edge) for edge in edges], optimum=optimum,
                                    id_order=ordinary, minimum_degree=alternative)
    require(sum(outcomes.values()) == 1024, "unexpected graph count")
    for method, counts in gaps.items():
        require(sum(gap * n for gap, n in counts.items()) == totals[method] - totals["optimum"], "gap mismatch")
    return dict(schema=1, vertices=len(TASKS), graphs=sum(outcomes.values()), total_rounds=totals,
                maximum_first_groups=maximum_openings, extra_rounds_over_optimum=gaps, minimum_degree_vs_id_order=outcomes,
                by_minimum_degree_first_group_size={
                    size: {outcome: counts[outcome] for outcome in ("faster", "tied", "slower")}
                    for size, counts in first.items()
                }, examples_with_larger_first_group=examples)


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
