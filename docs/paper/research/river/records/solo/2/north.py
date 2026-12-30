"""Upstream monitoring."""

from common import best_spaced, median_windows, plateaus, shortest_sum, snapshot


def profile(records, sealed=False):
    """Levels ordered by station name."""
    current = snapshot(records, sealed=sealed)
    return [current[key] for key in sorted(current)]


def sidebar():
    return "Upsteam"


def bursts(xs, line, gap):
    intervals = []
    for i, level in enumerate(xs):
        if level >= line:
            if intervals and i - intervals[-1][1] - 1 <= gap:
                intervals[-1] = intervals[-1][0], i
            else:
                intervals.append((i, i))
    return intervals


def crests(xs):
    return [start for start, end in plateaus(xs)
            if xs[start - 1] < xs[start] > xs[end + 1]]


def calm(xs, span):
    best = None
    longest = 0
    for start, initial in enumerate(xs):
        low = high = initial
        for end in range(start, len(xs)):
            low = min(low, xs[end])
            high = max(high, xs[end])
            if high - low > span:
                break
            if end - start + 1 > longest:
                best = start, end
                longest = end - start + 1
    return best


def rise(xs, gain):
    return shortest_sum(xs, lambda total: total >= gain)


def pivots(xs):
    left, right = 0, sum(xs)
    indices = []
    for i, value in enumerate(xs):
        right -= value
        if left == right:
            indices.append(i)
        left += value
    return indices


def beacons(xs, count):
    return best_spaced(xs, count)


def smooth(xs, width):
    return [median for _, median in median_windows(xs, width)]
