"""Exhaustive simple paths on small transport networks."""

from collections import Counter, defaultdict
from itertools import combinations


def fixtures():
    return [
        [],
        [[0, 1, 1]],
        [[1, 0, 7]],
        [[0, 1, 5], [1, 0, 2]],
        [[6, 3, 9], [3, 6, 4]],
        [[0, 4, 1], [4, 6, 2], [6, 1, 3]],
        [[0, 3, 1], [3, 1, 5], [0, 2, 4], [2, 1, 2], [0, 1, 6]],
        [[0, 3, 3], [3, 1, 2], [0, 2, 2], [2, 1, 2], [0, 1, 11]],
        [[5, 1, 6], [0, 5, 4], [5, 0, 3], [1, 5, 8]],
        [[0, 4, 2], [4, 3, 8], [3, 4, 1], [3, 6, 4], [1, 2, 2]],
        [[5, 3, 2], [5, 4, 2], [3, 1, 1], [4, 1, 1], [0, 5, 3]],
        [[0, 2, 3], [2, 1, 7], [1, 3, 5], [3, 0, 2], [1, 2, 1], [2, 0, 1]],
        [[4, 6, 1], [6, 5, 2], [5, 4, 4], [3, 0, 2], [0, 1, 3]],
        [[0, 1, 9], [0, 2, 3], [2, 1, 6], [2, 4, 1], [4, 1, 1], [1, 0, 2]],
        [[2, 0, 3], [0, 1, 6], [5, 4, 1], [1, 3, 2], [3, 6, 1]],
        [[0, 3, 3], [0, 2, 1], [2, 3, 2], [3, 2, 1], [2, 1, 4], [3, 1, 2]],
        [[0, 6, 1], [6, 5, 2], [5, 4, 3], [4, 3, 4], [3, 2, 5], [2, 1, 6],
         [0, 1, 25], [1, 0, 19], [0, 4, 6], [4, 1, 9], [3, 6, 7]],
        [[u, v, 1] for u in range(4) for v in range(4) if u != v],
        [[u, v, 1 + (u * 3 + v) % 8] for u in range(6) for v in range(6)
         if u != v and (u + v) % 3],
    ]


def _weak(nodes, arcs):
    groups = [{v} for v in nodes]
    for u, v in arcs:
        joined = [g for g in groups if u in g or v in g]
        if len(joined) == 2:
            joined[0].update(joined[1])
            groups.remove(joined[1])
    return sorted(sorted(g) for g in groups)


def _peel(nodes, arcs, batch):
    left = set(nodes)
    layers = []
    while left:
        ready = sorted(left - {v for u, v in arcs if u in left})
        if not ready:
            break
        take = ready if batch else ready[:1]
        layers.append(take)
        left.difference_update(take)
    return layers, sorted(left)


def _edges(path):
    return list(zip(path, path[1:]))


def reference(rows):
    fare = {(u, v): w for u, v, w in rows}
    arcs = sorted(fare)
    nodes = sorted({0, 1}.union(*arcs))
    mids = nodes[2:]
    out = {u: [v for a, v in arcs if a == u] for u in nodes}
    indeg = Counter(v for _, v in arcs)
    paths = defaultdict(list)
    cycles = []
    cost = {}

    def visit(path, total):
        start, end = path[0], path[-1]
        paths[start, end].append(path)
        cost[path] = total
        for v in out[end]:
            new = path + (v,)
            amount = total + fare[end, v]
            if v not in path:
                visit(new, amount)
            elif v == start == min(path):
                cycles.append(new)
                cost[new] = amount

    for u in nodes:
        visit((u,), 0)
    dist = {pair: min(cost[p] for p in ps) for pair, ps in paths.items()}
    radius = {u: max(dist[u, v] for v in nodes) for u in nodes
              if all((u, v) in dist for v in nodes)}
    regions = {tuple(v for v in nodes if (u, v) in dist and (v, u) in dist)
               for u in nodes}
    weak = _weak(nodes, arcs)
    layers, backlog = _peel(nodes, arcs, True)
    single, _ = _peel(nodes, arcs, False)
    trips = paths[0, 1]
    edges = {p: set(_edges(p)) for p in trips}
    fares = {p: [fare[e] for e in _edges(p)] for p in trips}
    counts = Counter(cost[p] for p in trips)
    best = min(counts, default=None)
    via = {v: [cost[p] for p in trips if v in p] for v in nodes}
    backup = {e: min((cost[p] for p in trips if e not in edges[p]), default=None)
              for e in arcs}
    forest = []
    for e in sorted(arcs, key=fare.get):
        if len(_weak(nodes, forest + [e])) < len(nodes) - len(forest):
            forest.append(e)

    def winner(candidates, key):
        p = min(candidates, key=key, default=None)
        return list(p) if p else None

    return {
        "route_stops": nodes,
        "route_trips": len(trips),
        "route_budget": best,
        "route_express": winner(trips, lambda p: (len(p), cost[p], p)),
        "route_boarding": out[0],
        "route_scenic": winner(trips, lambda p: (-len(p), p)),
        "route_discount": min((cost[p] - (max(fares[p]) + 1) // 2 for p in trips), default=None),
        "route_bottleneck": min((max(fares[p]) for p in trips), default=None),
        "route_via": [[v, min(via[v], default=None)] for v in nodes],
        "route_takings": sum(fare.values()),
        "route_distance": [[v, dist.get((0, v))] for v in nodes],
        "route_diameter": max(dist.values()),
        "route_centers": [u for u in radius if radius[u] == min(radius.values())],
        "route_returns": [u for u in nodes[1:] if (0, u) in dist and (u, 0) in dist],
        "route_terminals": [u for u in nodes if not out[u]],
        "route_islands": weak,
        "route_regions": sorted(map(list, regions)),
        "route_changes": sum((v, u) not in dist for u, v in arcs),
        "route_articulations": [v for v in nodes if len(_weak(
            set(nodes) - {v}, [e for e in arcs if v not in e])) > len(weak)],
        "route_origins": [u for u in nodes if not indeg[u]],
        "route_bridges": [list(e) for e in arcs if len(_weak(nodes, set(arcs) - {e})) > len(weak)],
        "route_fragile": [list(e) for e in arcs if trips and backup[e] is None],
        "route_mandatory": [v for v in mids if trips and len(via[v]) == len(trips)],
        "route_corridors": sorted(map(list, set().union(*(edges[p] for p in trips if cost[p] == best)))),
        "route_direct": fare.get((0, 1)),
        "route_alternate": sorted(counts)[1] if len(counts) > 1 else None,
        "route_spectrum": [[k, counts[k]] for k in sorted(counts)],
        "route_balance": winner(trips, lambda p: (max(fares[p]) - min(fares[p]), cost[p], p)),
        "route_twins": min((cost[p] + cost[q] for p, q in combinations(trips, 2)
                            if edges[p].isdisjoint(edges[q])), default=None),
        "route_reciprocal": sum(u < v and (v, u) in fare for u, v in arcs),
        "route_circuits": len(cycles),
        "route_round": winner((p for p in cycles if p[0] == 0), lambda p: (cost[p], p)),
        "route_loops": sorted({v for p in cycles for v in p}),
        "route_schedule": None if backlog else [a[0] for a in single],
        "route_departures": [[v, len(out[v])] for v in nodes],
        "route_layers": layers,
        "route_backlog": backlog,
        "route_bypass": [list(e) for e in arcs if dist[e] < fare[e]],
        "route_shortcuts": [list(e) for e in arcs if any(
            len(p) > 2 and cost[p] == fare[e] for p in paths[e])],
        "route_peak": max(fare.values(), default=None),
        "route_cover": winner((p for p in trips if len(p) == len(nodes)), lambda p: (cost[p], p)),
        "route_parity": min((cost[p] for p in trips if len(p) % 2), default=None),
        "route_rising": sum(xs == sorted(set(xs)) for xs in fares.values()),
        "route_transfer": [[v, len(via[v])] for v in mids],
        "route_imbalance": [v for v in nodes if len(out[v]) != indeg[v]],
        "route_backup": [[*e, backup[e]] for e in arcs],
        "route_detour": [v for v in mids if len(via[v]) < len(trips)
                         and via[v].count(best) == counts[best]],
        "route_shuttle": min((cost[p] + cost[q] for p in trips for q in paths[1, 0]
                              if set(p[1:-1]).isdisjoint(q[1:-1])), default=None),
        "route_deadends": [v for v in nodes if (0, v) in dist and (v, 1) not in dist],
        "route_forest": sum(fare[e] for e in forest),
    }
