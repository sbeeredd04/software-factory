"""Reference cases for the marina reports. Each input record is a tuple."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations, groupby
from operator import itemgetter
from random import Random


def _groups(rows, index=0):
    groups = defaultdict(list)
    for row in sorted(rows, key=lambda r: (r[2], r[3], r)):
        groups[row[index]].append(row)
    return sorted(groups.items())


def _slots(rows):
    slots = defaultdict(list)
    for r in rows:
        for t in range(r[2], r[3]):
            slots[t].append(r)
    return sorted(slots.items())


def _runs(times):
    for _, items in groupby(enumerate(times), lambda pair: pair[1] - pair[0]):
        block = [t for i, t in items]
        yield block[0], block[-1] + 1


def _span(r):
    return r[3] - r[2]


def _overlap(a, b):
    return max(0, min(a[3], b[3]) - max(a[2], b[2]))


def berth_gaps(rows):
    """List (pier,start,end) for maximal internal vacant intervals of at least two ticks between occupied ticks."""
    out = []
    for p, group in _groups(rows):
        occupied = dict(_slots(group))
        vacant = [t for t in range(min(occupied), max(occupied)) if t not in occupied]
        out.extend((p, s, e) for s, e in _runs(vacant) if e - s >= 2)
    return out


def berth_double(rows):
    """For every pier list (pier,ticks) counting ticks with at least two distinct boats. Count each tick once."""
    return [(p, sum(len({r[1] for r in busy}) > 1 for t, busy in _slots(g)))
            for p, g in _groups(rows)]


def berth_moves(rows):
    """For consecutive rows per boat in time order, count changes of pier with a gap of 0 to 2 ticks inclusive. List positive (from_pier,to_pier,count)."""
    counts = Counter((a[0], b[0]) for _, g in _groups(rows, 1)
                     for a, b in zip(g, g[1:]) if a[0] != b[0] and 0 <= b[2] - a[3] <= 2)
    return sorted((a, b, n) for (a, b), n in counts.items())


def berth_peak(rows):
    """Choose the earliest tick maximizing distinct occupied piers. Return (tick,sorted_unique_pier_list) or None."""
    return min(((t, sorted({r[0] for r in busy})) for t, busy in _slots(rows)),
               key=lambda x: (-len(x[1]), x[0]), default=None)


def berth_invoice(rows):
    """List (boat,total) for every boat. Charge the highest active rate across piers per tick, with a cap of 12 per fixed block of four ticks starting at tick 0."""
    out = []
    for b, g in _groups(rows, 1):
        bill = Counter()
        for t, busy in _slots(g):
            bill[t // 4] += max(r[4] for r in busy)
        out.append((b, sum(min(12, v) for v in bill.values())))
    return out


def berth_reject(rows):
    """Each pier starts free. In time order accept a row if it starts at or after the last accepted end. List (pier,start,boat) for rejected rows."""
    out = []
    for p, g in _groups(rows):
        free = 0
        for _, b, s, e, _ in g:
            if s < free:
                out.append((p, s, b))
            else:
                free = e
    return sorted(out)


def berth_optimum(rows):
    """For every pier list (pier,best_revenue) maximizing the sum of each row’s duration times its rate over a subset of mutually nonoverlapping rows."""
    out = []
    for p, g in _groups(rows):
        best = {}
        for r in sorted(g, key=itemgetter(3)):
            value = _span(r) * r[4] + max((n for end, n in best.items() if end <= r[2]), default=0)
            best[r[3]] = max(best.get(r[3], 0), value)
        out.append((p, max(best.values())))
    return out


def berth_anchors(rows):
    """For each pier choose the boat covering the most distinct ticks there, ties by smallest boat. List (pier,boat,ticks)."""
    out = []
    for p, g in _groups(rows):
        n, b = min((-len(_slots(h)), b) for b, h in _groups(g, 1))
        out.append((p, b, -n))
    return out


def berth_coincidence(rows):
    """For each distinct boat pair list (smaller_boat,larger_boat,ticks) if they share any pier for at least two distinct ticks. Count once per tick across piers."""
    counts = Counter()
    for t, busy in _slots(rows):
        counts.update({pair for p, g in _groups(busy)
                       for pair in combinations(sorted({r[1] for r in g}), 2)})
    return sorted((a, b, n) for (a, b), n in counts.items() if n >= 2)


def berth_seam(rows):
    """List (pier,tick,ending_boat,starting_boat) for every pair of different boats whose rows at that pier end and start at the same tick."""
    return sorted((p, a[3], a[1], b[1]) for p, g in _groups(rows)
                  for a in g for b in g if a[1] != b[1] and a[3] == b[2])


def berth_sessions(rows):
    """Merge each boat's intervals across piers if overlapping, touching or separated by one tick. List (boat,start,end,row_count) for merged groups containing multiple rows."""
    out = []
    for b, g in _groups(rows, 1):
        start, end = g[0][2:4]
        n = 1
        for r in g[1:]:
            if r[2] > end + 1:
                if n > 1:
                    out.append((b, start, end, n))
                start, end, n = r[2], r[3], 1
            else:
                end = max(end, r[3])
                n += 1
        if n > 1:
            out.append((b, start, end, n))
    return out


def berth_shadow(rows):
    """List each (pier,boat,start,end) whose interval is contained in a single strictly longer row on that pier with at least its rate. Include same-boat matches."""
    return sorted(a[:4] for p, g in _groups(rows) for a in g
                  if any(_overlap(a, b) == _span(a) < _span(b) and b[4] >= a[4] for b in g))


def berth_daybook(rows):
    """Split every stay at multiples of six ticks. List (block_index,pier,gross) for occupied pier blocks, using tick // 6 and summing every active rate each tick."""
    gross = Counter()
    for t, busy in _slots(rows):
        for r in busy:
            gross[t // 6, r[0]] += r[4]
    return sorted((d, p, n) for (d, p), n in gross.items())


def berth_roundtrip(rows):
    """Compress consecutive identical piers in each boat's time order. List (boat,home,away) per consecutive triple home-away-home, allowing overlapping triples."""
    out = []
    for b, g in _groups(rows, 1):
        route = [p for p, _ in groupby(g, itemgetter(0))]
        out.extend((b, a, x) for a, x, y in zip(route, route[1:], route[2:]) if a == y)
    return sorted(out)


def berth_yield_rank(rows):
    """Rank all piers by descending gross divided by distinct occupied ticks, ties by pier. Return pier IDs in rank order. Gross sums duration times rate for all rows."""
    rates = [(-Fraction(sum(_span(r) * r[4] for r in g), len(_slots(g))), p)
             for p, g in _groups(rows)]
    return [p for rate, p in sorted(rates)]


def berth_blackout(rows):
    """Return the longest interval when every pier appearing in the input is simultaneously occupied, ties by earliest start. Return (start,end) or None."""
    all_piers = {r[0] for r in rows}
    times = [t for t, busy in _slots(rows) if {r[0] for r in busy} == all_piers]
    return min(_runs(times), key=lambda x: (x[0] - x[1], x[0]), default=None)


def berth_surplus(rows):
    """For every boat list (boat,lost_ticks). From the sum of its row durations subtract one for each tick when it occupies exactly one pier and no other boat uses that pier. Duplicate rows on that pier count as one tick of credit."""
    costs = Counter()
    for t, busy in _slots(rows):
        for b, g in _groups(busy, 1):
            piers = {r[0] for r in g}
            alone = len(piers) == 1 and not any(r[0] in piers and r[1] != b for r in busy)
            costs[b] += len(g) - int(alone)
    return sorted(costs.items())


def berth_lanes(rows):
    """At each pier allocate numbered lanes from 1 in time order, reusing the smallest lane free at start. List (pier,lane,boat,start) for all allocations to lanes above 1."""
    out = []
    for p, g in _groups(rows):
        ends = []
        for _, b, start, end, _ in g:
            lane = next((i for i, stop in enumerate(ends) if stop <= start), len(ends))
            if lane == len(ends):
                ends.append(0)
            ends[lane] = end
            if lane:
                out.append((p, lane + 1, b, start))
    return sorted(out)


def berth_rises(rows):
    """In each pier's time order find the longest strictly rate-increasing consecutive run. List (pier,first_start,length) even for singleton runs. Prefer earliest position."""
    out = []
    for p, g in _groups(rows):
        start = best = best_at = 0
        for i, r in enumerate(g):
            if i and r[4] <= g[i-1][4]:
                start = i
            if i - start + 1 > best:
                best = i - start + 1
                best_at = start
        out.append((p, g[best_at][2], best))
    return out


def berth_switches(rows):
    """For each pier and occupied tick pick the highest-rate boat, ties by smallest ID. List (pier,tick,new_boat) for changes from the immediately preceding tick if it was occupied."""
    out = []
    for p, g in _groups(rows):
        prev = -2
        boat = None
        for t, busy in _slots(g):
            current = min(busy, key=lambda r: (-r[4], r[1]))[1]
            if t == prev + 1 and current != boat:
                out.append((p, t, current))
            prev, boat = t, current
    return out


def berth_partners(rows):
    """Connect piers visited by any common boat, including indirect links. Return sorted components as sorted lists of pier IDs including singletons."""
    parts = [{r[0] for r in g} for b, g in _groups(rows, 1)]
    result = []
    while parts:
        connected = parts.pop()
        while any(part & connected for part in parts):
            i = next(i for i, part in enumerate(parts) if part & connected)
            connected.update(parts.pop(i))
        result.append(sorted(connected))
    return sorted(result)


def berth_overrun(rows):
    """For each pair of overlapping rows for the same boat on different piers, list (boat,overlap_start,overlap_end,smaller_pier,larger_pier)."""
    return sorted((b, max(a[2], c[2]), min(a[3], c[3]), *sorted((a[0], c[0])))
                  for b, g in _groups(rows, 1) for a, c in combinations(g, 2)
                  if a[0] != c[0] and _overlap(a, c))


def berth_quartile(rows):
    """At each pier choose the smallest rate at which cumulative row duration in ascending rate order reaches at least 75% of total row duration. List (pier,rate)."""
    out = []
    for p, g in _groups(rows):
        total = sum(map(_span, g))
        count = 0
        for r in sorted(g, key=itemgetter(4)):
            count += _span(r)
            if count * 4 >= 3 * total:
                out.append((p, r[4]))
                break
    return out


def berth_wake(rows):
    """Find the four-tick window with most row starts, ties by most distinct starting boats then earliest nonnegative start. Return (start,row_count,boat_count) or None."""
    if not rows:
        return None
    candidates = []
    for s in range(max(r[2] for r in rows) + 1):
        boats = [r[1] for r in rows if s <= r[2] < s + 4]
        candidates.append((s, len(boats), len(set(boats))))
    return min(candidates, key=lambda x: (-x[1], -x[2], x[0]))


def berth_chain(rows):
    """For each pier list (pier,length) of a longest chain of rows where each next row starts exactly at the preceding end and changes boat."""
    out = []
    for p, g in _groups(rows):
        lengths = []
        for i, r in enumerate(g):
            lengths.append(1 + max((lengths[j] for j, a in enumerate(g[:i])
                                    if a[3] == r[2] and a[1] != r[1]), default=0))
        out.append((p, max(lengths)))
    return out


def berth_refunds(rows):
    """For each pier tick waive all charges except one highest active rate. Break ties by time order. List positive (boat,total_waived) across all piers."""
    out = Counter()
    for p, g in _groups(rows):
        for t, busy in _slots(g):
            for r in sorted(busy, key=lambda r: -r[4])[1:]:
                out[r[1]] += r[4]
    return sorted((b, n) for b, n in out.items() if n)


def berth_cleaning(rows):
    """At each pier process rows in time order. Delay starts until one full tick after the previous actual end, preserving durations. List (pier,boat,original_start,actual_start) for delayed rows."""
    out = []
    for p, g in _groups(rows):
        free = 0
        for r in g:
            start = max(r[2], free)
            if start > r[2]:
                out.append((p, r[1], r[2], start))
            free = start + _span(r) + 1
    return sorted(out)


def berth_firsts(rows):
    """Group boats by their first start tick across all piers. Only for simultaneous debuts list (tick,sorted_unique_boats) with at least two boats."""
    starts = defaultdict(list)
    for b, g in _groups(rows, 1):
        starts[g[0][2]].append(b)
    return sorted((t, boats) for t, boats in starts.items() if len(boats) > 1)


def berth_discount(rows):
    """At each pier give each boat its first three occupied ticks free. For every pier list (pier,net) charging the lowest active rate per boat on its remaining ticks there."""
    return [(p, sum(min(r[4] for r in busy) for b, h in _groups(g, 1)
                    for t, busy in _slots(h)[3:])) for p, g in _groups(rows)]


def berth_loyal(rows):
    """For boats visiting multiple piers list (boat,preferred_pier,gross) choosing the largest total row charge there, ties by earliest visit start then smallest pier. A row costs duration times rate."""
    out = []
    for b, g in _groups(rows, 1):
        choices = [(-sum(_span(r) * r[4] for r in h), h[0][2], p) for p, h in _groups(g)]
        if len(choices) > 1:
            gross, _, p = min(choices)
            out.append((b, p, -gross))
    return out


def _board(r):
    return min(r[4], r[5])


def ferry_queue(rows):
    """Per route carry unserved demand forward to the next sailing in time order. List (route,maximum_queue,final_queue) measuring after departures, starting at zero."""
    out = []
    for route, g in _groups(rows):
        peak = waiting = 0
        for r in g:
            waiting = max(0, waiting + r[5] - r[4])
            peak = max(peak, waiting)
        out.append((route, peak, waiting))
    return out


def ferry_expiry(rows):
    """Per route let excess demand try only the next sailing in time order, ahead of new demand. List (route,lost) including unserved demand after the final sailing."""
    out = []
    for route, g in _groups(rows):
        old = lost = 0
        for r in g:
            lost += max(0, old - r[4])
            old = max(0, r[5] - max(0, r[4] - old))
        out.append((route, lost + old))
    return out


def ferry_urgent(rows):
    """At each departure tick pool all seats across routes. Serve rows by descending demand, ties in time order. List (tick,route,hull,unserved) for every shortfall."""
    out = []
    for t, g in _groups(rows, 2):
        seats = sum(r[4] for r in g)
        for r in sorted(g, key=lambda r: -r[5]):
            if r[5] > seats:
                out.append((t, r[0], r[1], r[5] - seats))
            seats = max(0, seats - r[5])
    return sorted(out)


def ferry_boarding(rows):
    """Per hull list (hull,passenger_ticks,empty_seat_ticks) summing boarded and unused seats respectively weighted by duration."""
    return [(h, sum(_board(r) * _span(r) for r in g),
             sum((r[4] - _board(r)) * _span(r) for r in g)) for h, g in _groups(rows, 1)]


def ferry_headway(rows):
    """Per route with at least two distinct departures list (route,median,maximum) for successive gaps between distinct departure ticks. Use the lower median."""
    out = []
    for route, g in _groups(rows):
        starts = sorted({r[2] for r in g})
        if len(starts) > 1:
            gaps = sorted(b - a for a, b in zip(starts, starts[1:]))
            out.append((route, gaps[(len(gaps)-1)//2], gaps[-1]))
    return out


def ferry_fastest(rows):
    """Choose each route's shortest sailing with at least half its seats filled, ties by most boarded then time order. List (route,hull,departure,duration) for qualifying routes."""
    out = []
    for route, g in _groups(rows):
        best = min((r for r in g if 2 * _board(r) >= r[4]),
                   key=lambda r: (_span(r), -_board(r)), default=None)
        if best:
            out.append((route, best[1], best[2], _span(best)))
    return out


def ferry_transfer(rows):
    """For every arrival find the first departure in time order on a different route with spare seats 1 to 3 ticks after arrival. List (arrival_tick,from_route,to_route,wait) for matches, allowing reuse."""
    out = []
    ordered = sorted(rows, key=lambda r: (r[2], r[3], r))
    for a in rows:
        for b in ordered:
            if a[0] != b[0] and b[4] > b[5] and 1 <= b[2] - a[3] <= 3:
                out.append((a[3], a[0], b[0], b[2] - a[3]))
                break
    return sorted(out)


def ferry_recovery(rows):
    """For consecutive rows in each hull's time order list (hull,second_departure,missing_ticks) for positive turnaround deficits. Require one tick after arrival on the same route and three on a change. Keep schedules fixed."""
    out = []
    for hull, g in _groups(rows, 1):
        for a, b in zip(g, g[1:]):
            loss = a[3] + (1 if a[0] == b[0] else 3) - b[2]
            if loss > 0:
                out.append((hull, b[2], loss))
    return sorted(out)


def ferry_overtakes(rows):
    """Count pairs per route where a later departure arrives strictly earlier on another hull. List (route,count,total_arrival_difference) for positive counts."""
    out = []
    for route, g in _groups(rows):
        leads = [a[3] - b[3] for a, b in combinations(g, 2)
                 if a[2] < b[2] and a[3] > b[3] and a[1] != b[1]]
        if leads:
            out.append((route, len(leads), sum(leads)))
    return out


def ferry_streak(rows):
    """List (route,start_tick,count) for every maximal run of at least two consecutive full sailings per route in time order. Overloaded sailings count as full."""
    out = []
    for route, g in _groups(rows):
        for full, items in groupby(g, lambda r: r[5] >= r[4]):
            run = list(items)
            if full and len(run) >= 2:
                out.append((route, run[0][2], len(run)))
    return sorted(out)


def ferry_stranded(rows):
    """At each tick total boarded riders afloat for each route. Return (route,tick,count) for the largest positive total, ties by earliest tick then smallest route. Return None if absent."""
    choices = [(route, t, sum(map(_board, busy))) for route, g in _groups(rows)
               for t, busy in _slots(g)]
    return min((x for x in choices if x[2]), key=lambda x: (-x[2], x[1], x[0]), default=None)


def ferry_lulls(rows):
    """For each hull list (hull,idle_ticks) counting idle ticks strictly between first departure and last arrival, excluding one tick at the beginning of each idle interval."""
    out = []
    for hull, g in _groups(rows, 1):
        blocks = list(_runs(t for t, busy in _slots(g)))
        out.append((hull, sum(b[0] - a[1] - 1 for a, b in zip(blocks, blocks[1:]))))
    return out


def ferry_crossing(rows):
    """For each pair of different routes list (smaller_route,larger_route,score) if positive. Score sums the lesser of their two total boarded counts afloat at each tick."""
    costs = Counter()
    for t, busy in _slots(rows):
        for (a, x), (b, y) in combinations(_groups(busy), 2):
            costs[a, b] += min(sum(map(_board, x)), sum(map(_board, y)))
    return sorted((a, b, n) for (a, b), n in costs.items() if n)


def ferry_revive(rows):
    """Per route compare each sailing with the prior two in time order. List (route,departure,boarded) when both predecessors had strictly less than half occupancy and this sailing is at least half full."""
    return sorted((route, c[2], _board(c)) for route, g in _groups(rows)
                  for a, b, c in zip(g, g[1:], g[2:])
                  if 2*a[5] < a[4] and 2*b[5] < b[4] and 2*c[5] >= c[4])


def ferry_ratio(rows):
    """Rank hulls by decreasing total boarded divided by total seats, ties by more total seats then hull ID. Return a list of (hull,whole_percent) rounding down after ranking."""
    ranking = []
    for hull, g in _groups(rows, 1):
        seats = sum(r[4] for r in g)
        ranking.append((-Fraction(sum(map(_board, g)), seats), -seats, hull))
    return [(h, int(-rate * 100)) for rate, n, h in sorted(ranking)]


def ferry_platoon(rows):
    """Per route cluster sailings linked by successive departure gaps of at most one tick in time order. List (route,first_departure,last_departure,total_demand) for clusters using multiple distinct hulls."""
    out = []
    for route, g in _groups(rows):
        for s, e in _runs(sorted({r[2] for r in g})):
            block = [r for r in g if s <= r[2] < e]
            if len({r[1] for r in block}) > 1:
                out.append((route, s, e-1, sum(r[5] for r in block)))
    return out


def ferry_shuttle(rows):
    """For each hull choose a maximum count of nonoverlapping sailings by repeatedly taking the earliest arrival available, ties by time order. List (hull,list_of_chosen_routes) in sailing sequence within each hull."""
    out = []
    for hull, g in _groups(rows, 1):
        free = 0
        routes = []
        for r in sorted(g, key=itemgetter(3)):
            if r[2] >= free:
                free = r[3]
                routes.append(r[0])
        out.append((hull, routes))
    return out


def ferry_margin(rows):
    """Each boarded rider earns 3 and each sailing costs duration plus seats. List (route,starting_reserve,net) for every route. Reserve is the minimum nonnegative initial cash keeping balance nonnegative after each row in time order. Net excludes the reserve."""
    out = []
    for route, g in _groups(rows):
        cash = reserve = 0
        for r in g:
            cash += 3 * _board(r) - r[4] - _span(r)
            reserve = max(reserve, -cash)
        out.append((route, reserve, cash))
    return out


def ferry_pool(rows):
    """For each route group departures by tick // 5. List (route,block_index,rescued) if pooling seats within the group increases boarded count. Rescued is that increase."""
    out = []
    for route, g in _groups(rows):
        for block, items in groupby(g, lambda r: r[2] // 5):
            h = list(items)
            gain = min(sum(r[4] for r in h), sum(r[5] for r in h)) - sum(map(_board, h))
            if gain:
                out.append((route, block, gain))
    return out


def ferry_patience(rows):
    """For each route find the smallest nonnegative integer number of extra seats added to every sailing so total unmet demand without carryover is at most one tenth of total demand. List (route,extra_per_sailing)."""
    out = []
    for route, g in _groups(rows):
        demand = sum(r[5] for r in g)
        extra = 0
        while sum(max(0, r[5]-r[4]-extra) for r in g) * 10 > demand:
            extra += 1
        out.append((route, extra))
    return out


def ferry_relay(rows):
    """Return the most sailings in a sequence with strictly positive boardings throughout, changing route and hull each step and departing 0 to 2 ticks after previous arrival. Return 0 if none."""
    paths = []
    for r in sorted(rows, key=itemgetter(2)):
        if _board(r):
            length = 1 + max((n for a, n in paths if a[0] != r[0] and a[1] != r[1]
                              and 0 <= r[2] - a[3] <= 2), default=0)
            paths.append((r, length))
    return max((n for r, n in paths), default=0)


def ferry_rescue(rows):
    """Process overloaded sailings in time order. Each takes as many seats as possible up to its shortfall from one sailing on a different route with remaining spare seats at the same departure tick. Prefer largest remaining spare then time order. List positive (departure,donor_route,recipient_route,count) transfers."""
    ordered = sorted(rows, key=lambda r: (r[2], r[3], r))
    spare = [max(0, r[4]-r[5]) for r in ordered]
    out = []
    for r in ordered:
        if r[5] <= r[4]:
            continue
        candidates = [i for i, a in enumerate(ordered) if a[2] == r[2] and a[0] != r[0] and spare[i]]
        if candidates:
            i = max(candidates, key=lambda i: spare[i])
            amount = min(spare[i], r[5] - r[4])
            spare[i] -= amount
            out.append((r[2], ordered[i][0], r[0], amount))
    return sorted(out)


def ferry_changes(rows):
    """For each hull count distinct routes among every three consecutive sailings in time order. List (hull,last_departure,first_route,last_route) for windows with three different routes."""
    return sorted((hull, c[2], a[0], c[0]) for hull, g in _groups(rows, 1)
                  for a, b, c in zip(g, g[1:], g[2:]) if len({a[0], b[0], c[0]}) == 3)


def ferry_minority(rows):
    """For each route list (route,sorted_hull_list) containing hulls with strictly less than one quarter of total boarded on that route. Include only hulls serving the route. Omit empty lists."""
    out = []
    for route, g in _groups(rows):
        total = sum(map(_board, g))
        small = [h for h, subset in _groups(g, 1) if sum(map(_board, subset))*4 < total]
        if small:
            out.append((route, small))
    return out


def ferry_surge(rows):
    """For each route with positive demand find the shortest consecutive slice in time order carrying at least half total demand, ties by earliest position. List (route,first_departure,last_departure,row_count)."""
    out = []
    for route, g in _groups(rows):
        total = sum(r[5] for r in g)
        if total:
            width, i = min((w, i) for w in range(1, len(g)+1) for i in range(len(g)-w+1)
                           if 2 * sum(r[5] for r in g[i:i+w]) >= total)
            out.append((route, g[i][2], g[i+width-1][2], width))
    return out


def ferry_ballast(rows):
    """Per hull in time order replace each empty sailing's demand by the most recent positive original demand on that hull, capped at current seats. List (hull,departure,added) for positive additions."""
    out = []
    for hull, g in _groups(rows, 1):
        latest = 0
        for r in g:
            if r[5]:
                latest = r[5]
            elif latest:
                out.append((hull, r[2], min(r[4], latest)))
    return sorted(out)


def ferry_landing(rows):
    """At each arrival tick disembark boarded riders in ascending hull order, ties by time order. A shared dock handles eight riders per tick, with no carryover. List (tick,hull,route,overflow) for each positive overflow."""
    out = []
    for t, g in _groups(rows, 3):
        room = 8
        for r in sorted(g, key=itemgetter(1)):
            if _board(r) > room:
                out.append((t, r[1], r[0], _board(r) - room))
            room = max(0, room - _board(r))
    return sorted(out)


def ferry_standby(rows):
    """Reserve one seat on each departure with at least four seats unless the previous sailing on this route in time order had unmet demand after reservations. List (route,total_reserved,total_boarded_after_reservations)."""
    out = []
    for route, g in _groups(rows):
        reserved = served = 0
        shortage = False
        for r in g:
            hold = int(r[4] >= 4 and not shortage)
            reserved += hold
            served += min(r[4] - hold, r[5])
            shortage = r[4] - hold < r[5]
        out.append((route, reserved, served))
    return out


def ferry_duplicates(rows):
    """For each route and departure tick with repeated hull IDs, keep just one row per hull maximizing boarded then minimizing duration then time order. List (route,tick,discarded_rows,discarded_demand) for affected groups."""
    out = []
    for route, g in _groups(rows):
        for t, subset in _groups(g, 2):
            keep = [min(h, key=lambda r: (-_board(r), _span(r))) for hull, h in _groups(subset, 1)]
            if len(keep) < len(subset):
                out.append((route, t, len(subset)-len(keep),
                            sum(r[5] for r in subset) - sum(r[5] for r in keep)))
    return out


def ferry_imbalance(rows):
    """Track cumulative departures minus arrivals per hull after all events at each tick. List (hull,first_tick,peak) for hulls whose maximum exceeds one, using the first tick of that maximum."""
    out = []
    for hull, g in _groups(rows, 1):
        t, busy = max(_slots(g), key=lambda pair: len(pair[1]))
        if len(busy) > 1:
            out.append((hull, t, len(busy)))
    return out


def _inputs(ferry):
    yield []
    if ferry:
        yield [('R', 'H', 0, 1, 4, 0)]
        yield [('A', 'Y', 3, 5, 4, 4), ('A', 'X', 1, 3, 4, 4),
               ('B', 'Y', 1, 3, 4, 4), ('B', 'X', 3, 5, 4, 4)]
        core = [
            ('A', 'X', 0, 8, 7, 1), ('A', 'X', 0, 8, 5, 2),
            ('A', 'Y', 1, 4, 5, 8), ('B', 'X', 1, 4, 6, 0),
            ('C', 'X', 2, 4, 5, 5), ('B', 'Z', 4, 6, 4, 9),
            ('A', 'Z', 4, 7, 5, 5), ('C', 'Y', 4, 5, 6, 2),
            ('B', 'X', 6, 8, 8, 12), ('A', 'X', 7, 8, 5, 5),
            ('A', 'X', 7, 8, 5, 5), ('C', 'Y', 11, 13, 8, 0),
            ('C', 'Z', 10, 12, 6, 6), ('B', 'Z', 14, 15, 6, 2),
        ]
    else:
        yield [('P', 'V', 2, 4, 0)]
        yield [('A', 'Y', 3, 5, 4), ('A', 'X', 1, 3, 4),
               ('B', 'Y', 1, 3, 4), ('B', 'X', 3, 5, 4)]
        core = [
            ('A', 'X', 0, 4, 5), ('A', 'Y', 0, 7, 5),
            ('A', 'X', 1, 3, 2), ('B', 'X', 3, 4, 1),
            ('B', 'X', 4, 6, 4), ('A', 'Z', 4, 6, 6),
            ('A', 'X', 6, 7, 7), ('C', 'Z', 3, 5, 2),
            ('A', 'Y', 10, 11, 0), ('A', 'Y', 10, 11, 0),
            ('A', 'Z', 11, 13, 4), ('B', 'Z', 13, 14, 1),
            ('B', 'Y', 14, 15, 3), ('B', 'Y', 14, 16, 2),
        ]
    for i in range(6):
        rows = list(core)
        if i:
            rows.extend((('DABC'[j % 4], 'WXYZ'[j // 3 % 4], (j*7+i) % 12,
                          (j*7+i) % 12 + 1 + (i+j) % 5, 1 + (j+i) % 9)
                         + (((i*j+2) % 12,) if ferry else ()) for j in range(i+2)))
        adjusted = []
        for j, row in enumerate(rows):
            a, b, start, end, value, *rest = row
            if i and j % 3 == 2:
                value += i % 4
            adjusted.append((a + str(i), b + str(7-i), start+i, end+i, value, *rest))
        rotated = adjusted[i:] + adjusted[:i]
        yield rotated[::2][::-1] + rotated[1::2]

    # Independent schedules keep edge case coverage separate from the dense examples.
    for seed in (125, 321, 456, 893):
        rng = Random(seed)
        rows = []
        for _ in range(12 + seed % 9):
            start = rng.randrange(20)
            row = (rng.choice(('Q', 'F', 'M')), rng.choice(('J', 'W', 'K', 'E')),
                   start, start + rng.randint(1, 9), rng.randint(1, 12))
            if ferry:
                row += (rng.randrange(16),)
            rows.append(row)
        yield rows
    if ferry:
        yield [('A' if i % 2 else 'B', 'X' if i % 2 else 'Y',
                i*2, i*2 + 2, 3+i, 2+i) for i in range(7)]
    else:
        yield [('A', 'X', 5, 7, 0), ('A', 'Y', 5, 7, 0),
               ('B', 'M', 4, 6, 0), ('C', 'N', 9, 10, 0)]


def cases():
    for name, report in tuple(globals().items()):
        if name.startswith(('berth_', 'ferry_')) and callable(report):
            for rows in _inputs(name.startswith('ferry_')):
                yield name, rows, report(rows)
