"""Check linked map queries on a fixed mix of rectangular dock layouts."""
from collections import Counter, deque
from itertools import combinations
import random

from market_oracle import cases as sales


def evaluate(grid):
    height, width = len(grid), len(grid[0])
    cells = [(r, c) for r in range(height) for c in range(width)]
    tiles = {p: grid[p[0]][p[1]] for p in cells}
    traversable = {k for k, v in tiles.items() if v != "#"}
    gates = sorted(k for k, v in tiles.items() if v == "G")
    loads = sorted(k for k, v in tiles.items() if v == "L")
    walls = sorted(set(cells) - traversable)
    directions = ((1,0),(-1,0),(0,1),(0,-1))

    def adjacent(p):
        return {(p[0]+r, p[1]+c) for r,c in directions}

    def walk(starts, allowed=traversable):
        found = {p: 0 for p in starts if p in allowed}
        todo = deque(found)
        while todo:
            p = todo.popleft()
            for q in (adjacent(p) & allowed) - found.keys():
                found[q] = found[p]+1
                todo.append(q)
        return found

    def zones(region):
        todo = set(region)
        while todo:
            part = set(walk([min(todo)], region))
            yield part
            todo -= part

    def edge(p):
        return p[0] in (0, height-1) or p[1] in (0, width-1)

    access = walk(gates)
    route = {p: walk([p]) for p in gates+loads}
    groups = list(zones(traversable))
    def active(allowed):
        return len(set(walk(gates, allowed)) & set(loads))

    # closed | List all loads no gate can reach.
    yield "closed", [p for p in loads if p not in access]
    # depth | List (load, minimum steps from a gate) for reachable loads, by descending steps then load.
    yield "depth", sorted([(p, access[p]) for p in loads if p in access], key=lambda t:(-t[1],t[0]))
    # ties | List loads with at least two equally nearest reachable gates.
    yield "ties", [p for p in loads if p in access and sum(route[g].get(p)==access[p] for g in gates)>1]
    # loads | List (gate, assigned load count) assigning every reachable load to a nearest gate, smaller gate winning ties. Include idle gates.
    booked = Counter(min(g for g in gates if route[g].get(p)==access[p]) for p in loads if p in access)
    yield "loads", [(g,booked[g]) for g in gates]
    # overlap | Count pairs of gates able to reach the same load in at most three steps each. Count each pair once.
    yield "overlap", sum(any(max(route[g].get(p,4),route[h].get(p,4))<=3 for p in loads) for g,h in combinations(gates,2))
    # isolation | List gates unable to reach a different gate even if they can reach a load.
    yield "isolation", [g for g in gates if len(set(route[g]) & set(gates))==1]
    # covered | Count all traversable cells within two steps of a gate and two of a load.
    loads_near = walk(loads)
    yield "covered", sum(d<=2 and loads_near.get(p,3)<=2 for p,d in access.items())
    # frontier | List reachable cells with no traversable neighbour farther from its nearest gate than the cell is from its own.
    yield "frontier", sorted(p for p,d in access.items() if all(access[q]<=d for q in adjacent(p)&traversable))
    # shell | Count cells for each minimum gate distance starting at distance 0, as a flat list. End at the largest finite distance, [] if none.
    yield "shell", [list(access.values()).count(i) for i in range(max(access.values(), default=-1)+1)]
    # detour | List (gate, load, steps minus Manhattan distance) only for reachable pairs with a strictly positive difference.
    yield "detour", [(g,p,delta) for g in gates for p in loads if p in route[g] and (delta:=route[g][p]-abs(p[0]-g[0])-abs(p[1]-g[1]))>0]
    # span | Give the largest shortest path length between any two connected loads, or 0 if none.
    yield "span", max((route[p][q] for p,q in combinations(loads,2) if q in route[p]), default=0)
    # rendezvous | List every traversable cell minimizing the maximum distance to all loads. Require at least one load and reachability from every load.
    radii = {p:max(route[q][p] for q in loads) for p in traversable if loads and all(p in route[q] for q in loads)}
    yield "rendezvous", sorted(p for p,d in radii.items() if d==min(radii.values()))
    # zones | List (minimum cell, size, gate count, load count) per connected traversable region.
    yield "zones", [(min(z),len(z),len(z.intersection(gates)),len(z.intersection(loads))) for z in groups]
    # trapped | List (minimum cell, size) per connected traversable region touching no boundary.
    yield "trapped", [(min(z),len(z)) for z in groups if not any(map(edge,z))]
    # fence | Sum the number of cell sides adjacent to walls or outside for cells reachable from a gate.
    yield "fence", sum(len(adjacent(p)-traversable) for p in access)
    # channel | Count connected traversable regions touching both left and right edges, even if no gate.
    yield "channel", sum({0,width-1}<={p[1] for p in z} for z in groups)
    # blocks | List sizes of connected wall components in descending order, retaining duplicates.
    yield "blocks", sorted((len(z) for z in zones(set(walls))), reverse=True)
    # bays | List all open floor cells with exactly one traversable neighbour and reachable from a gate.
    floors = {p for p in traversable if tiles[p]=="."}
    yield "bays", sorted(p for p in floors if p in access and len(adjacent(p)&traversable)==1)
    # strands | List (floor, lost load count) for open floors whose closure would strictly reduce the number of loads reachable from any gate.
    value = active(traversable)
    yield "strands", sorted((p,d) for p in floors if (d:=value-active(traversable-{p}))>0)
    # breach | List (wall, gain in reachable load count) for every one-wall removal giving a positive gain.
    yield "breach", [(p,d) for p in walls if (d:=active(traversable|{p})-value)>0]
    # bridge | List walls adjacent to at least two distinct connected traversable regions.
    yield "bridge", [p for p in walls if sum(bool(z&adjacent(p)) for z in groups)>=2]
    # essential | List (gate, lost load count) for every gate when it becomes ordinary floor, including zero losses.
    yield "essential", [(p,value-len(set(walk(set(gates)-{p}))&set(loads))) for p in gates]
    # shortcuts | List (wall, saving) if opening just this wall reduces the sum of nearest gate distances over loads already reachable. Ignore newly reachable loads.
    valid = [p for p in loads if p in access]
    savings = [(p,sum(access[q]-d[q] for q in valid)) for p in walls for d in [walk(gates,traversable|{p})]]
    yield "shortcuts", [(p,v) for p,v in savings if v]
    # links | Count unordered pairs of connected loads whose route remains possible with every gate blocked simultaneously.
    yield "links", sum(q in walk([p],traversable-set(gates)) for p,q in combinations(loads,2))
    # visibility | List (gate, load) pairs sharing a row or column with no intervening wall. Other gates and loads are transparent.
    visible = []
    for g in gates:
        for dr,dc in directions:
            r,c=g
            while (p:=(r+dr,c+dc)) in traversable:
                r,c=p
                if p in loads:
                    visible.append((g,p))
    yield "visibility", sorted(visible)
    # first | List (gate, load) pairs where that load is the first non-floor tile in one cardinal direction.
    yield "first", sorted((g,p) for g,p in visible if not any(q!=p and q!=g and route[g][q]+route[p][q]==route[g][p]
                                     for q in (set(gates+loads)&route[g].keys())))
    # squares | List top left cells of fully traversable 2 by 2 squares with exactly one gate and at least one load.
    yield "squares", [p for p in cells for r,c in [p] for z in [{p,(r+1,c),(r,c+1),(r+1,c+1)}]
                      if z<=traversable and len(z.intersection(gates))==1 and z.intersection(loads)]
    # crosses | List open floors with all four neighbours traversable, with both a gate and a load among these neighbours.
    yield "crosses", sorted(p for p in floors if adjacent(p)<=traversable and adjacent(p).intersection(loads) and adjacent(p).intersection(gates))
    # relay | Count (gate, load) pairs connected by some shortest path passing through another load.
    yield "relay", sum(any(q!=p and q in route[g] and route[g][q]+route[q][p]==route[g][p] for q in loads)
                       for g in gates for p in loads if p in route[g])
    # backtrack | List loads for which every shortest path from any nearest gate must pass through at least one other load. Exclude unreachable loads.
    yield "backtrack", [p for p in valid if walk(gates, (traversable-set(loads))|{p}).get(p)!=access[p]]
    # owners | List (load, number of gates with distance at most one step above the minimum) for all reachable loads.
    yield "owners", [(p,sum(route[g].get(p,1000000)<=access[p]+1 for g in gates)) for p in valid]
    # repeat | Count distinct triples (gate, first load, second load) with different loads where a shortest path to second load passes through first.
    yield "repeat", sum(route[g][q]+route[q][p]==route[g][p] for g in gates for p in loads for q in loads if q!=p and {p,q}<=route[g].keys())
    # toll | List traversable cells lying on a shortest route between the first and last gates in coordinate order. Include both endpoints. Return [] if disconnected or fewer than two gates.
    yield "toll", sorted(p for p in traversable if len(gates)>1 and all(p in route[g] for g in gates[::len(gates)-1])
                         and route[gates[0]][p]+route[gates[-1]][p]==route[gates[0]][gates[-1]])
    # nearest | List (load, other load, distance) for each load with a reachable different load, choosing the nearest one, smaller coordinate on ties.
    yield "nearest", [(p,q,route[p][q]) for p in loads if (others:=set(loads)&route[p].keys()-{p})
                      for q in [min(others,key=lambda x:(route[p][x],x))]]
    # islands | Count connected components made only of open floor, excluding every gate and load.
    yield "islands", sum(1 for _ in zones(floors))
    # shadows | List wall cells with two opposite neighbours both reachable from a gate, whether or not it is the same gate.
    yield "shadows", [p for r,c in walls for p in [(r,c)] if ((r-1,c) in access and (r+1,c) in access) or ((r,c-1) in access and (r,c+1) in access)]


def cases():
    yield from sales()
    boards = [["G"], ["L"], ["##"], ["..."], ["GLGL","L..L","L#L."], ["G..#L","##.##","L..#G"],
              ["#####","#GL.#","#####"], ["GL.LLG"], ["G.L.G","LL.LL"], ["G#.L","..#L","L#L#"]]
    rng = random.Random(97241)
    for _ in range(19):
        boards.append(["".join(rng.choices(".#GL", weights=(4,3,2,2), k=7)) for _ in range(5)])
    for grid in boards:
        for name, value in evaluate(grid):
            yield "yard_"+name, grid.copy(), value
