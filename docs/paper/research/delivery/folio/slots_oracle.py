"""Expected results for the reading room section."""

from collections import Counter
from itertools import combinations


def fixtures():
    return [
        [],
        [("hall", 0, 24)],
        [("a", 12, 13)],
        [("z", 23, 24), ("a", 0, 1), ("Z", 0, 1), ("z", 0, 1)],
        [("r", 4, 7), ("r", 1, 3), ("r", 2, 5), ("r", 7, 8), ("r", 10, 11)],
        [("a", 2, 6), ("a", 2, 6), ("a", 2, 6), ("b", 2, 6)],
        [("m", 1, 8), ("m", 1, 2), ("m", 4, 8), ("m", 2, 5), ("m", 11, 24)],
        [("c", 10, 12), ("b", 11, 13), ("c", 12, 14), ("b", 10, 12), ("a", 12, 13)],
        [("x", 4, 8), ("x", 12, 16), ("x", 20, 24), ("y", 8, 12)],
        [("a", 9, 12), ("a", 12, 15), ("a", 9, 12), ("a", 12, 13), ("b", 12, 15)],
        [("", 0, 24), ("A", 3, 6), ("a", 6, 9), ("", 5, 23), ("", 7, 8)],
        [("r", h, h + 1) for h in reversed(range(24))],
    ]


def _runs(flags):
    result = []
    start = None
    for hour, flag in enumerate([*flags, False]):
        if flag and start is None:
            start = hour
        elif not flag and start is not None:
            result.append((start, hour))
            start = None
    return result


def reference(rows):
    hours = range(24)
    indices = range(len(rows))
    rooms = sorted({r for r, _, _ in rows})
    starts = Counter(s for _, s, _ in rows)
    ends = Counter(e for _, _, e in rows)
    events = starts + ends
    groups = {r: [i for i in indices if rows[i][0] == r] for r in rooms}
    load = {r: [0] * 24 for r in rooms}
    for r, s, e in rows:
        for h in range(s, e):
            load[r][h] += 1
    active = [sum(load[r][h] for r in rooms) for h in hours]
    occupied = [[r for r in rooms if load[r][h]] for h in hours]
    parallel = list(map(len, occupied))
    idle = _runs(n == 0 for n in active)
    gaps = {r: _runs(n == 0 for n in load[r]) for r in rooms}
    pairs = []
    handoffs = []
    contained = set()
    pair_hours = 0
    clusters = {}
    greedy = {}
    for r, members in groups.items():
        for i, j in combinations(members, 2):
            _, a, b = rows[i]
            _, c, d = rows[j]
            shared = min(b, d) - max(a, c)
            if shared > 0:
                pairs.append((i, j))
                pair_hours += shared
            if b == c:
                handoffs.append((i, j))
            if d == a:
                handoffs.append((j, i))
            if (a, b) != (c, d):
                if a <= c and d <= b:
                    contained.add(j)
                if c <= a and b <= d:
                    contained.add(i)

        parts = []
        right = 0
        for i in sorted(members, key=lambda i: rows[i][1]):
            _, start, end = rows[i]
            if start >= right:
                parts.append([])
            parts[-1].append(i)
            right = max(right, end)
        clusters[r] = sorted(map(sorted, parts))

        greedy[r] = []
        right = 0
        for i in sorted(members, key=lambda i: (rows[i][2], rows[i][1], i)):
            if rows[i][1] >= right:
                greedy[r].append(i)
                right = rows[i][2]

    conflicting = {i for pair in pairs for i in pair}
    return {
        "slot_conflict_runs": {r: _runs(n >= 2 for n in load[r]) for r in rooms},
        "slot_peak_rooms": [(h, occupied[h]) for h in hours if parallel[h] == max(parallel) > 0],
        "slot_clusters": clusters,
        "slot_count": len(rows),
        "slot_gaps": {r: [(a, b) for a, b in gaps[r] if a > 0 and b < 24] for r in rooms},
        "slot_pair_hours": pair_hours,
        "slot_parallel": parallel,
        "slot_start_counts": [starts[h] for h in hours],
        "slot_longest_gap": max(idle, key=lambda t: t[1] - t[0], default=None),
        "slot_greedy": greedy,
        "slot_rooms": rooms,
        "slot_load": load,
        "slot_spare": [len(rooms) - n for n in parallel],
        "slot_peak_hour": max(hours, key=active.__getitem__) if rows else None,
        "slot_duration": sum(active),
        "slot_idle": {r: load[r].count(0) for r in rooms},
        "slot_noon": [i for i, (_, s, e) in enumerate(rows) if s <= 12 < e],
        "slot_solo": [i for i in indices if i not in conflicting],
        "slot_stack": {r: max(load[r]) for r in rooms},
        "slot_handoffs": sorted(handoffs),
        "slot_conflict_pairs": sorted(pairs),
        "slot_busy": 24 - active.count(0),
        "slot_totals": {r: sum(load[r]) for r in rooms},
        "slot_starts": sorted(starts),
        "slot_last": max(ends, default=None),
        "slot_first": min(starts, default=None),
        "slot_cover": {r: 24 - load[r].count(0) for r in rooms},
        "slot_merged": {r: _runs(load[r]) for r in rooms},
        "slot_double": sum(profile.count(2) for profile in load.values()),
        "slot_active": active,
        "slot_histogram": dict(Counter(e - s for _, s, e in rows)),
        "slot_unique": sorted(set(rows)),
        "slot_duplicates": [i for i in indices if rows[i] in rows[:i]],
        "slot_earliest": min(indices, key=lambda i: rows[i][1:], default=None),
        "slot_longest": max(sorted(rows), key=lambda t: t[2] - t[1], default=None),
        "slot_churn": max(sorted(events), key=events.__getitem__, default=None),
        "slot_contained": sorted(contained),
        "slot_empty_hours": [h for h in hours if active[h] == 0],
        "slot_popular": max(rooms, key=lambda r: len(groups[r]), default=None),
        "slot_four": {r: [h for h in range(21) if not any(load[r][h:h + 4])] for r in rooms},
    }
