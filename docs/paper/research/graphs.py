"""Reproduce graphs.json from the checkout's feature selector, without running any tests.

    python3.12 -B docs/paper/research/graphs.py > docs/paper/research/graphs.json

Use Python 3.11 or newer. Each small labelled graph has equal weight. Each
feature is verified and has one distinct check. The edited file is private.
Names are literal, so exact set intersection reproduces the previous one-hop
policy. The oracle follows directed edges supplied by the fixture, independent
of the selector. Counts of selected commands measure neither time nor faults.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from collections.abc import Iterable
from graphlib import CycleError, TopologicalSorter
from itertools import combinations, permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "plugins" / "factory"))
from factory_cli import feature_select  # noqa: E402


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def subsets(items):
    items = tuple(items)
    for size in range(len(items) + 1):
        yield from combinations(items, size)


def entries(names: Iterable[str], status: str) -> dict:
    # Give isolates their own files. Only the data experiment needs runnable tests.
    return {v: dict(status=status, files=[f"{v}.py"], reads=[], writes=[],
                    tests=[f"check-{v}"] if status == "verified" else []) for v in names}


def conflicts() -> dict:
    names = "abcde"
    groups, optimum, minimum = {}, {}, {}
    gaps = Counter()
    for edges in subsets(combinations(names, 2)):
        features = entries(names, "pending")
        for a, b in edges:
            for v in (a, b):
                features[v]["files"].append(f"shared-{a}-{b}.py")
        result = feature_select.parallel(features)
        seen = {(c["a"], c["b"]) for c in result["conflicts"]}
        require(seen == set(edges) and not result["unmapped"], "incorrect conflict map")

        # Independent oracle. Try all 32 subsets, including the empty set.
        legal = [set(s) for s in subsets(names) if all(a not in s or b not in s for a, b in edges)]
        chosen = set(result["group"])
        require(len(chosen) == len(result["group"]) and chosen in legal, "unsafe group")
        require(not any(chosen < s for s in legal), "non-maximal group")
        key = frozenset(edges)
        groups[key] = result["group"]
        optimum[key] = max(map(len, legal))
        minimum[key] = min(len(s) for s in legal if not any(s < t for t in legal))
        gaps[optimum[key] - len(chosen)] += 1

    # Every renaming is another labelled graph already measured by parallel().
    # Look up that result instead of calling the selector another 122,880 times.
    spreads = Counter()
    for edges, best in optimum.items():
        sizes = []
        for order in permutations(names):
            rename = dict(zip(names, order))
            mapped = frozenset(tuple(sorted((rename[x], rename[y]))) for x, y in edges)
            sizes.append(len(groups[mapped]))
        # Placing any maximal set first realizes it under name-order selection.
        require(max(sizes) == best and min(sizes) == minimum[edges], "incorrect order extremes")
        spreads[max(sizes) - min(sizes)] += 1

    star = frozenset(("a", v) for v in "bcde")
    renamed = frozenset((v, "e") for v in "abcd")
    require(len(groups) == 2**10 and groups[star] == ["a"] and groups[renamed] == list("abcd"),
            "unexpected count or star result")
    return dict(vertices=5, graphs=len(groups), maximal_groups=len(groups),
                below_maximum=len(groups) - gaps[0], maximum_minus_selected=gaps,
                affected_by_renaming=len(groups) - spreads[0], largest_minus_smallest_by_renaming=spreads,
                star=dict(center_first=groups[star], center_last=groups[renamed], maximum=optimum[star]))


def distances(source: str, edges: tuple) -> dict:
    """Shortest paths by breadth-first search, including the edited vertex at distance 0."""
    distance = {source: 0}
    frontier = {source}
    while frontier:
        frontier = {b for a, b in edges if a in frontier and b not in distance}
        distance.update(dict.fromkeys(frontier, 1 + max(distance.values())))
    return distance


def one_hop(features: dict, source: str) -> set[str]:
    """Former policy on this domain. Keep all readers and co-writers of an edited feature's outputs."""
    written = set(features[source]["writes"])
    return {source} | {v for v, f in features.items() if written.intersection(f["reads"] + f["writes"])}


def compare(features: dict, source: str, reachable: set[str]) -> tuple[set[str], set[str]]:
    direct = one_hop(features, source)
    result = feature_select.select(features, [f"{source}.py"])
    selected = set(result["selected"])
    expected = [{"feature": v, "command": f"check-{v}"} for v in sorted(selected)]
    require(result["selected"] == sorted(selected) and result["tests"] == expected and not result["skipped"],
            "expected one command per selected vertex")
    require(selected == direct | reachable, "lost adjacent check, missed reachable reader or selected unrelated work")
    return direct, selected


def record(count: Counter, chosen: set[str], reachable: set[str]) -> bool:
    missed = reachable - chosen
    count["edits"] += 1
    count["edits_omitting_reachable_features"] += bool(missed)
    count["omitted_downstream_features"] += len(missed)
    count["reachable_downstream_features"] += len(reachable) - 1
    count["covered_downstream_features"] += len(reachable & chosen) - 1
    count["selected_checks"] += len(chosen)  # Includes the edited feature itself.
    return bool(missed)


def data_flow() -> dict:
    names = "abcd"
    rules = ("one_hop", "transitive")
    results = {rule: dict(acyclic=Counter(), cyclic=Counter()) for rule in rules}
    paths = Counter()
    for edges in subsets(permutations(names, 2)):
        features = entries(names, "verified")
        graph = TopologicalSorter()
        for a, b in edges:
            data = f"value-{a}-{b}"
            features[a]["writes"].append(data)
            features[b]["reads"].append(data)
            graph.add(b, a)
        try:
            graph.prepare()
            kind = "acyclic"
        except CycleError:
            kind = "cyclic"
        incomplete = dict.fromkeys(rules, False)
        for source in names:
            distance = distances(source, edges)
            paths.update(distance.values())
            reachable = set(distance)
            choices = compare(features, source, reachable)
            require(choices[0] == {v for v, d in distance.items() if d <= 1}, "one-hop mismatch")
            for rule, chosen in zip(rules, choices, strict=True):
                incomplete[rule] |= record(results[rule][kind], chosen, reachable)
                if edges == (("a", "b"), ("b", "c")) and source == "a":
                    results[rule]["chain"] = dict(edges=edges, edited=source, selected=sorted(chosen),
                                                  omitted=sorted(reachable - chosen))
        for rule in rules:
            results[rule][kind]["graphs"] += 1
            results[rule][kind]["graphs_with_an_omission"] += incomplete[rule]

    # Half the graphs have the direct arc. Without it, 7/16 have a length-two path.
    # A shortest path of length three has two possible orders with six free arcs each.
    require(paths == {0: 4 * 4096, 1: 12 * 2048, 2: 12 * 2048 * 7 // 16, 3: 12 * 2 * 64},
            "shortest-path counts disagree with combinatorics")
    for counts in results.values():
        total = counts["acyclic"].copy()
        total.update(counts["cyclic"])  # Preserve zero counts.
        counts["all_graphs"] = total
        require(total["graphs"] == 4096 and counts["acyclic"]["graphs"] == 543, "graph count mismatch")
    old, new = (results[rule]["all_graphs"] for rule in rules)
    require(old["edits_omitting_reachable_features"] == 9216 and old["omitted_downstream_features"] == paths[2] + paths[3],
            "historical one-hop counts changed")
    require(new["selected_checks"] == sum(paths.values()), "incorrect command total")
    added = {kind: results["transitive"][kind]["selected_checks"] - results["one_hop"][kind]["selected_checks"]
             for kind in ("acyclic", "cyclic", "all_graphs")}
    return dict(vertices=4, **results, shortest_distances=paths, added_checks=added)


def large_maps() -> dict:
    """One root edit per 250-feature fixture. Shared writers keep an adjacent check each."""
    names = tuple(f"v{i:03d}" for i in range(250))
    source = names[0]
    cases = {}
    for kind in ("independent", "chain", "fan_out", "shared_writers"):
        features = entries(names, "verified")
        edges = ()
        if kind == "chain":
            edges = tuple(zip(names, names[1:]))
        elif kind == "fan_out":
            edges = tuple((source, v) for v in names[1:])
        elif kind == "shared_writers":
            edges = tuple((v, names[-2]) for v in names[:-2]) + ((names[-2], names[-1]),)
        for a, b in edges:
            # Each reader has one input name. Several writers can supply that input.
            data = f"input-{b}"
            features[a]["writes"].append(data)
            features[b]["reads"] = [data]
        reachable = set(distances(source, edges))
        old, new = compare(features, source, reachable)
        cases[kind] = dict(reachable_downstream_features=len(reachable) - 1,
                           one_hop_omitted=len(reachable - old), transitive_omitted=len(reachable - new),
                           one_hop_checks=len(old), transitive_checks=len(new), added_checks=len(new - old),
                           retained_co_writer_checks=len(old - reachable))
    return dict(vertices_per_map=len(names), edits_per_map=1, edited=source, cases=cases)


if __name__ == "__main__":
    print(json.dumps(dict(schema=2, parallel=conflicts(), select=data_flow(), large_maps=large_maps()),
                     sort_keys=True, indent=2))
