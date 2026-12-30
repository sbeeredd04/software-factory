"""Independent small terrain examples and expected values."""

from itertools import product


def fixtures():
    return [
        [[0]], [[-5]], [[4]], [[3, 3, 2, 4, 0, -1]], [[2], [-2], [4], [4], [3]],
        [[1, 1], [1, 1]], [[-3, -1], [0, -6]], [[1, 0], [0, 2]],
        [[1, 2, 1], [3, -4, 3], [4, 3, 1]],
        [[-1, 3, -2], [1, 0, 2], [0, 4, 0]],
        [[3, -1, 2, 2], [1, 2, 1, -1], [0, -2, 2, 4]],
        [[8, 1, 2, 3], [7, 6, 5, 4]],
        [[1, 1, 1], [1, 1, 1], [1, 1, 1]],
        [[1, 0, 1, 1, 1], [1, 1, 1, 0, 1], [0, 0, 0, 1, 1], [1, 2, 3, 1, 2]],
        [[9, 3, 6, 7, 8, 8], [9, 0, 0, 7, -9, 3], [4, 2, 2, 6, -4, 6],
         [5, 5, 1, 5, 6, 5], [3, 7, 5, 4, 5, 1]],
        [[0, 0, -4], [-1, -7, -2], [-1, -1, -2], [0, -1, 0]],
        [[3, 2, 3], [1, 1, 1], [1, 1, 2], [0, 1, 1], [2, 3, 1]],
        [[-2, 1, 3, -3, 1], [1, 2, 2, -1, 0]],
    ]


def reference(rows):
    h, w = len(rows), len(rows[0])
    rr, cc = range(h), range(w)
    cells = list(product(rr, cc))
    a = {(r, c): rows[r][c] for r, c in cells}
    land = {p for p in cells if a[p] > 0}
    water = a.keys() - land
    edge = {(r, c) for r, c in cells if r in (0, h - 1) or c in (0, w - 1)}
    dirs = [(-1, 0), (0, -1), (0, 1), (1, 0)]
    adj = {p: [(p[0]+i, p[1]+j) for i, j in dirs if (p[0]+i, p[1]+j) in a]
           for p in cells}
    box = {(r, c): {q for q in cells if abs(q[0]-r) <= 1 and abs(q[1]-c) <= 1}
           for r, c in cells}

    def table(fn):
        return [[fn((r, c)) for c in cc] for r in rr]

    def select(fn):
        return [list(p) for p in cells if fn(p)]

    def groups(pool, links=adj):
        remaining = set(pool)
        while remaining:
            stack = [remaining.pop()]
            part = set(stack)
            while stack:
                more = remaining.intersection(links[stack.pop()])
                stack.extend(more)
                part.update(more)
                remaining.difference_update(more)
            yield part

    islands = list(groups(land))
    flats = list(groups(cells, {p: [q for q in adj[p] if a[q] == a[p]] for p in cells}))
    sizes = {p: len(g) for g in flats for p in g}
    start, end = cells[0], cells[-1]

    def costs(initial, advance, allowed=a):
        best = dict(initial)
        pending = set(allowed)
        while pending.intersection(best):
            p = min(pending.intersection(best), key=best.get)
            pending.remove(p)
            for q in pending.intersection(adj[p]):
                best[q] = min(best.get(q, 9999), advance(best[p], a[p], a[q]))
        return best

    def step(v, x, y):
        return v + 1

    ford = costs({start: 0} if start in land else {}, step, land)
    escape = costs({p: 0 for p in water}, step)
    rise = costs({start: 0}, lambda v, x, y: v + max(0, y-x))
    crest = costs({start: a[start]}, lambda v, x, y: max(v, y))
    ramp = costs({start: 0}, lambda v, x, y: max(v, abs(y-x)))
    flood = costs({p: a[p] for p in edge}, lambda v, x, y: max(v, y))
    tunnel = costs({start: int(start in water)}, lambda v, x, y: v + (y <= 0))

    routes = []
    def walk(p, path):
        if p == end:
            routes.append(path)
        for q in adj[p]:
            if q > p:
                walk(q, path + [q])

    walk(start, [start])
    dry = [path for path in routes if land.issuperset(path)]
    turns = [sum(x[0] != z[0] and x[1] != z[1] for x, z in zip(path, path[2:]))
             for path in dry]

    spiral = []
    layer = rows
    while layer:
        spiral.extend(layer[0])
        layer = list(zip(*layer[1:]))[::-1]

    def sight(p):
        total = 0
        for i, j in dirs:
            r, c = p
            while (r+i, c+j) in a:
                r, c = r+i, c+j
                total += 1
                if a[r, c] >= a[p]:
                    break
        return total

    blocks = []
    camps = field = 0
    for r, c in cells:
        for i in range(r+1, h+1):
            for j in range(c+1, w+1):
                rect = set(product(range(r, i), range(c, j)))
                if i-r == j-c == 2:
                    blocks.append(sum(a[p] for p in rect))
                if rect <= land:
                    camps += i-r == j-c
                    field = max(field, len(rect))

    def drain(p):
        while True:
            q = min([p] + adj[p], key=a.get)
            if q == p:
                return list(p)
            p = q

    runoff = set(edge)
    for _ in cells:
        runoff |= {q for p in runoff for q in adj[p] if a[q] >= a[p]}
    climb = {}
    for p in sorted(cells, key=a.get):
        climb[p] = 1 + max((climb[q] for q in adj[p] if a[q] < a[p]), default=0)

    dunes = []
    for row in rows:
        dunes.append(1)
        for x, y in zip(row, row[1:]):
            if y > x:
                dunes[-1] += 1
            else:
                dunes.append(1)

    profile = []
    for col in zip(*rows):
        lo, hi = min(col), max(col)
        profile.append([lo, col.index(lo), hi, h - 1 - col[::-1].index(hi)])

    return {
        'grid_relief': max(a.values()) - min(a.values()),
        'grid_coast': sum(4 - len(land.intersection(adj[p])) for p in land),
        'grid_cliffs': [[list(p), list(q)] for p in cells for q in adj[p]
                        if p < q and abs(a[p]-a[q]) >= 3],
        'grid_summits': select(lambda p: all(a[p] > a[q] for q in adj[p])),
        'grid_terraces': table(sizes.get),
        'grid_land': len(land),
        'grid_islands': sorted(map(len, islands), reverse=True),
        'grid_lakes': sum(g.isdisjoint(edge) for g in groups(water)),
        'grid_headlands': select(lambda p: p in land and len(land.intersection(adj[p])) == 1),
        'grid_straits': sum(sum(bool(g.intersection(adj[p])) for g in islands) >= 2 for p in water),
        'grid_span': w,
        'grid_ford': ford.get(end, -1),
        'grid_escape': table(lambda p: escape.get(p, -1)),
        'grid_ascent': rise[end],
        'grid_pass': crest[end],
        'grid_origin': a[start],
        'grid_ramp': ramp[end],
        'grid_trails': len(dry),
        'grid_ridge': max(sum(a[p] for p in path) for path in routes),
        'grid_switchbacks': min(turns, default=-1),
        'grid_east': [row[-1] for row in rows],
        'grid_spiral': spiral,
        'grid_sweep': [a[r, c] for c in cc for r in (rr if c % 2 == 0 else reversed(rr))],
        'grid_horizon': select(lambda p: all(x < a[p] for x in rows[p[0]][:p[1]])),
        'grid_sight': table(sight),
        'grid_total': sum(a.values()),
        'grid_blocks': max(blocks, default=None),
        'grid_camps': camps,
        'grid_field': field,
        'grid_shelter': select(lambda p: p not in edge and all(a[q] >= a[p]+2 for q in adj[p])),
        'grid_floor': select(lambda p: a[p] == min(a.values())),
        'grid_drain': table(drain),
        'grid_runoff': select(runoff.__contains__),
        'grid_climb': max(climb.values()),
        'grid_peaks': sum(all(a[q] <= a[p] for p in g for q in adj[p]) for g in flats),
        'grid_means': [sum(row) // w for row in rows],
        'grid_fill': table(lambda p: max(a[p], min(map(a.get, adj[p]), default=a[p]))),
        'grid_shadow': table(lambda p: max(a[r, p[1]] for r in range(p[0]+1)) - a[p]),
        'grid_stripes': [sum(a[p] for p in cells if sum(p) == k) for k in range(h+w-1)],
        'grid_basins': table(lambda p: flood[p]-a[p]),
        'grid_corners': sum(a[p] for p in set(product([0, h-1], [0, w-1]))),
        'grid_majority': table(lambda p: int(2*len(box[p] & land) > len(box[p]))),
        'grid_tunnel': tunnel[end],
        'grid_dunes': dunes,
        'grid_bridge': select(lambda p: p in land and len(list(groups(land-{p}))) > len(islands)),
        'grid_depth': -sum(a[p] for p in water),
        'grid_diagonal': len(list(groups(land, box))),
        'grid_profile': profile,
        'grid_roughness': table(lambda p: sum(abs(a[p]-a[q]) for q in adj[p])),
        'grid_saddle': select(lambda p: max(rows[p[0]]) == a[p] == profile[p[1]][0]),
    }
