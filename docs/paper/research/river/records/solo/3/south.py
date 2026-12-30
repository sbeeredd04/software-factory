"""Downstream monitoring."""

from common import best_spaced, median_windows, plateaus, shortest_sum, snapshot


def changes(records, sealed=False):
    """Differences between consecutive levels ordered by station name."""
    current = snapshot(records, sealed=sealed)
    ordered = [current[key] for key in sorted(current)]
    return [y - x for x, y in zip(ordered, ordered[1:])]


def legend():
    return "Gauge  level"


def dips(xs, line, minimum):
    runs = []
    i = 0
    while i < len(xs):
        if xs[i] >= line:
            i += 1
            continue
        start = i
        deficit = 0
        while i < len(xs) and xs[i] < line:
            deficit += line - xs[i]
            i += 1
        if i - start >= minimum:
            runs.append((start, i - 1, deficit))
    return runs


def turns(xs):
    indices = []
    for start, end in plateaus(xs):
        left, value, right = xs[start - 1], xs[end], xs[end + 1]
        if left < value > right or left > value < right:
            indices.append(end)
    return indices


def survey(xs, count):
    best = None
    longest = 0
    for start in range(len(xs)):
        distinct = set()
        for end in range(start, len(xs)):
            distinct.add(xs[end])
            if len(distinct) > count:
                break
            if end - start + 1 > longest:
                best = start, end
                longest = end - start + 1
    return best


def match(xs, target):
    return shortest_sum(xs, lambda total: total == target)


def crossings(xs, line):
    previous = None
    indices = []
    for i, level in enumerate(xs):
        if level == line:
            continue
        above = level > line
        if previous is not None and above != previous:
            indices.append(i)
        previous = above
    return indices


def gates(xs, count):
    # Two pairs overlap exactly when their starts are adjacent.
    return best_spaced([x + y for x, y in zip(xs, xs[1:])], count)


def drain(xs, width):
    return [sum(abs(value - median) for value in window)
            for window, median in median_windows(xs, width)]
