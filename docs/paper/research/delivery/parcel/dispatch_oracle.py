"""Enumerate ordered events, including ties and rejected parcels."""
import itertools

FIRST = ("winners", "slack", "state")
SECOND = ("badges", "left", "stamp", "receipt")
PROTECTED = ("counts", "held_mass")
BLOCKED = ("transmit", "ticker")


def examples():
    atoms = [(label, zone, mass, held)
             for zone in "ABC" for label, mass, held in
             [("x", 1, False), ("y", 8, False), ("x", 8, False), ("y", 9, False),
              ("x", 5, True)]]
    for n in range(4):
        yield from (list(rows) for rows in itertools.product(atoms, repeat=n))
    yield atoms
    yield list(reversed(atoms))
    yield [("z", "A", 12, False), ("d", "C", 3, False), ("zone-C", "C", 5, False),
           ("d", "A", 7, False), ("e", "B", 2, False), ("d", "A", 7, False)]


def expected(rows, latest=True):
    count = dict.fromkeys("ABC", 0)
    pending = 0
    accepted = []
    selected = {}
    for i, (_, zone, mass, hold) in enumerate(rows):
        if hold:
            pending += mass
            continue
        count[zone] += 1
        if mass > 8:
            continue
        accepted.append(i)
        if zone not in selected or mass > rows[selected[zone]][2] or (
                latest and mass == rows[selected[zone]][2]):
            selected[zone] = i
    winners = tuple(selected[z] for z in "CAB" if z in selected)
    slack = tuple(9 - rows[selected[z]][2] if z in selected else -2 for z in "CAB")
    mass = sum(rows[i][2] for i in winners)
    return dict(counts=tuple(count.values()), held_mass=pending, winners=winners, slack=slack,
                badges=tuple((rows[i][0], i) for i in winners),
                left=tuple(i for i in accepted if i not in winners),
                stamp=(len(winners), mass, sum(x for x in slack if x >= 0)))


def route_cases():
    """Use path enumeration on a small fixed graph, including after each deletion."""
    from collections import defaultdict
    from random import Random

    rng = Random(7284)
    vertices = range(5)
    pairs = list(itertools.product(vertices, repeat=2))
    samples = [[], [(2, 2, 1)], [(0, 4, 7), (0, 4, 4), (0, 1, 2), (1, 4, 2)],
               [(u, v, 1) for u, v in pairs], [(0, 1, 1), (1, 3, 2), (3, 4, 1), (4, 0, 2)]]
    for i in range(24):
        samples.append([(*rng.choice(pairs), rng.randrange(1, 10)) for _ in range(3 + 2*i)])
    for raw in samples:
        costs = defaultdict(list)
        for u, v, w in raw:
            costs[u, v].append(w)
        arcs = {k: min(c) for k, c in costs.items()}
        incoming = tuple(sum(v == i for _, v in arcs) for i in vertices)
        outgoing = tuple(sum(u == i for u, _ in arcs) for i in vertices)
        total = sum(arcs.values())
        gross = sum(w for _, _, w in raw)

        paths = defaultdict(list)
        for length in range(1, 6):
            for path in itertools.permutations(vertices, length):
                edges = tuple(itertools.pairwise(path))
                if all(e in arcs for e in edges):
                    paths[path[0], path[-1]].append((sum(arcs[e] for e in edges), path, edges))
        dist = {k: min((w for w, _, _ in paths[k]), default=-1) for k in pairs}
        far = max(dist.values())
        covered = {u: sum(dist[u, v] for v in vertices) for u in vertices
                   if all(dist[u, v] >= 0 for v in vertices)}
        through = paths[0, 4]
        used = [set(p) for _, p, _ in through]
        chosen = set.intersection(*used) if used else set()
        optimum = min((w for w, _, _ in through), default=-1)
        answers = {
            "in": incoming, "out": outgoing,
            "sinks": [i for i in vertices if incoming[i] and not outgoing[i]],
            "sources": [i for i in vertices if outgoing[i] and not incoming[i]],
            "isolated": [i for i in vertices if incoming[i]+outgoing[i] == 0],
            "balanced": [i for i in vertices if incoming[i] == outgoing[i] > 0],
            "loops": [(u, w) for (u, v), w in arcs.items() if u == v],
            "both": [(u, v) for u, v in arcs if u < v and (v, u) in arcs],
            "oneway": [(u, v) for u, v in arcs if (v, u) not in arcs],
            "missing": [(u, v) for u, v in pairs if u != v and (u, v) not in arcs],
            "parallel": [(*k, len(c)) for k, c in costs.items() if len(c) >= 2],
            "savings": (gross, total, gross-total),
            "spread": [(*k, max(c)-min(c)) for k, c in costs.items()],
            "cheap": [(i, min((arcs[u, v], v) for u, v in arcs if u == i)[1])
                      for i in vertices if outgoing[i]],
            "load": tuple(sum(w for (u, v), w in arcs.items() if u == i) for i in vertices),
            "imbalance": tuple(a-b for a, b in zip(outgoing, incoming)),
            "total": (len(arcs), total, max(arcs.values(), default=0)),
            "triangle": [(a, b, c) for a, b, c in itertools.combinations(vertices, 3)
                         if {(a, b), (b, c), (c, a)} <= arcs.keys()],
            "shortcut": [(u, v) for (u, v), w in arcs.items()
                         if any(arcs.get((u, i), 99)+arcs.get((i, v), 99) < w for i in vertices)],
            "matrix": tuple(tuple(dist[i, j] for j in vertices) for i in vertices),
            "to_hub": tuple(dist[i, 0] for i in vertices),
            "from_hub": tuple(dist[0, i] for i in vertices),
            "stranded": [i for i in vertices if dist[0, i] < 0],
            "no_return": [i for i in vertices if dist[0, i] >= 0 > dist[i, 0]],
            "disconnected": [k for k in pairs if dist[k] < 0],
            "far": [k for k in pairs if dist[k] == far],
            "closure": [k for k in pairs if k[0] != k[1] and dist[k] >= 0 and k not in arcs],
            "round": [(u, v, dist[u, v]+dist[v, u]) for u, v in pairs
                      if u < v and min(dist[u, v], dist[v, u]) >= 0],
            "components": {tuple(v for v in vertices if min(dist[u, v], dist[v, u]) >= 0)
                           for u in vertices},
            "radius": tuple(max(dist[u, v] for v in vertices) for u in vertices),
            "cover": list(covered),
            "center": [i for i in covered if covered[i] == min(covered.values())],
            "detour": [k for k in arcs if all(k in es for w, _, es in paths[k] if w == dist[k])],
            "bridges": [k for k in arcs if all(k in es for _, _, es in paths[k])],
            "cut": [i for i in vertices if any(ps and all(i in p[1:-1] for _, p, _ in ps)
                                                for ps in paths.values())],
            "avoid": tuple(min((w for w, p, _ in through if i not in p), default=-1) for i in (1,2,3)),
            "walks": [p for _, p, _ in through],
            "best": min(through)[1] if through else (),
            "long": min(((-len(p), p) for _, p, _ in through), default=(0, ()))[1],
            "costs": [w for w, _, _ in through],
            "required": chosen,
            "options": set().union(*used)-chosen,
            "optimal": [p for w, p, _ in through if w == optimum],
            "hops": tuple(sum(len(e) == i for _, _, e in through) for i in range(1, 5)),
            "tours": [p for _, p, _ in through if len(p) == 5],
        }
        assert len(answers) == 45
        for name, value in answers.items():
            yield "route_"+name, raw, value if isinstance(value, tuple) else tuple(sorted(value))
