"""Expected values for the book crate exercises."""

from collections import Counter
from itertools import combinations, groupby


def _adjacent(values):
    return zip(values, values[1:])


def fixtures():
    return [
        [],
        [30],
        [1],
        [15, 15],
        [10, 10, 10, 10, 10, 10],
        [30, 1, 29, 2, 28, 3, 27],
        [4, 5, 6, 7, 8, 9, 10, 11],
        [21, 16, 15, 10, 7, 5, 4, 1],
        [9, 3, 9, 12, 9, 3, 9],
        [12, 12, 18, 18, 6, 6, 6, 24],
        [4, 3, 4, 3, 2, 2, 1, 2, 3, 4],
        [8, 14, 16, 8, 13, 6, 12, 17, 1, 23, 7],
        [16, 16, 16, 17, 17, 30],
        [2, 2, 1, 2, 2, 1],
    ]


def _fewest(rows, limit):
    carts = []
    weights = sorted(rows, reverse=True)
    best = len(rows)

    def place(i):
        nonlocal best
        if len(carts) >= best:
            return
        if i == len(weights):
            best = len(carts)
            return
        weight = weights[i]
        seen = set()
        for j, (load, size) in enumerate(carts):
            if (load, size) in seen or load + weight > 30 or size >= limit:
                continue
            seen.add((load, size))
            carts[j] = (load + weight, size + 1)
            place(i + 1)
            carts[j] = (load, size)
        carts.append((weight, 1))
        place(i + 1)
        carts.pop()

    place(0)
    return best


def reference(rows):
    n = len(rows)
    indices = range(n)
    counts = Counter(rows)
    total = sum(rows)
    pairs = list(combinations(indices, 2))
    spans = [[i, j] for i, j in combinations(range(n + 1), 2)]

    def weight(span):
        return sum(rows[span[0]:span[1]])

    def longest(candidates):
        return min(candidates, key=lambda s: (s[0] - s[1], s), default=None)

    def descents_without(i):
        return sum(a > b for a, b in _adjacent(rows[:i] + rows[i + 1:]))

    rising = []
    best_load = []
    best_weight = 0
    exact = zigzag = 0
    split = False
    for size in range(n + 1):
        for subset in combinations(indices, size):
            values = [rows[i] for i in subset]
            load = sum(values)
            exact += load == 30
            split |= 2 * load == total
            if load <= 30 and (-load, list(subset)) < (-best_weight, best_load):
                best_weight, best_load = load, list(subset)
            if size > len(rising) and all(a < b for a, b in _adjacent(values)):
                rising = list(subset)
            diffs = [b - a for a, b in _adjacent(values)]
            if all(diffs) and all(a * b < 0 for a, b in _adjacent(diffs)):
                zigzag = max(zigzag, size)

    carts = []
    room = 0
    remaining = []
    for i, value in enumerate(rows):
        for cart in carts:
            if sum(rows[k] for k in cart) + value <= 30:
                cart.append(i)
                break
        else:
            carts.append([i])
        if value > room:
            room = 30
        room -= value
        remaining.append(room)

    return {
        "crate_min_carts": _fewest(rows, n),
        "crate_balanced_split": min(
            range(1, n), key=lambda i: abs(2 * sum(rows[:i]) - total), default=None
        ),
        "crate_rising": rising,
        "crate_exact_groups": exact,
        "crate_total": total,
        "crate_best_load": best_load,
        "crate_first_fit": carts,
        "crate_longest_light": longest(s for s in spans if weight(s) <= 30),
        "crate_zigzag": zigzag,
        "crate_heaviest": max(rows, default=None),
        "crate_double_carts": _fewest(rows, 2),
        "crate_drop_one": min(indices, key=descents_without, default=None),
        "crate_equal_sides": [i for i in indices if sum(rows[:i]) == sum(rows[i + 1:])],
        "crate_manifest": [[v, len(list(group))] for v, group in groupby(rows)],
        "crate_inversions": sum(rows[i] > rows[j] for i, j in pairs),
        "crate_distinct": len(counts),
        "crate_next_heavier": [
            next((j for j in range(i + 1, n) if rows[j] > rows[i]), None) for i in indices
        ],
        "crate_nearest_full": min(
            spans, key=lambda s: (abs(weight(s) - 30), s[1] - s[0], s), default=None
        ),
        "crate_first_repeat": next((i for i in indices if rows[i] in rows[:i]), None),
        "crate_three_sum": sum(sum(t) == 30 for t in combinations(rows, 3)),
        "crate_running_room": remaining,
        "crate_peak_indices": [
            i for i in range(1, n - 1) if rows[i - 1] < rows[i] > rows[i + 1]
        ],
        "crate_duplicate_free": longest(
            [i, j] for i, j in spans if len(set(rows[i:j])) == j - i
        ),
        "crate_lower_median": sorted(rows)[(n - 1) // 2] if n else None,
        "crate_equal_split": split,
        "crate_prefix_records": [v for i, v in enumerate(rows) if v > max(rows[:i], default=0)],
        "crate_consecutive": max(
            (j - i for i, j in spans if all(b == a + 1 for a, b in _adjacent(rows[i:j]))),
            default=0,
        ),
        "crate_mode": min(counts, key=lambda v: (-counts[v], v), default=None),
        "crate_largest_jump": max((abs(a - b) for a, b in _adjacent(rows)), default=0),
        "crate_rotated": min((rows[i:] + rows[:i] for i in indices), default=[]),
        "crate_unpaired": [v for v in counts if counts[v] % 2],
        "crate_exact_spans": sum(weight(s) == 30 for s in spans),
        "crate_heavy_indices": [i for i in indices if rows[i] > 15],
        "crate_smooth": all(abs(a - b) <= 5 for a, b in _adjacent(rows)),
        "crate_pair_gap": min((j - i for i, j in pairs if rows[i] == rows[j]), default=None),
        "crate_histogram": [counts[v] for v in range(1, 31)],
        "crate_mirror": rows == rows[::-1],
        "crate_weighted_sum": sum(i * v for i, v in enumerate(rows, 1)),
        "crate_shortfall": -total % 30,
        "crate_count": n,
    }
