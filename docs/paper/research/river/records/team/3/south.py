"""Downstream monitoring."""

from common import snapshot


def changes(records, sealed=False):
    """Differences between consecutive levels ordered by station name."""
    current = snapshot(records, sealed=sealed)
    ordered = [current[key] for key in sorted(current)]
    return [y - x for x, y in zip(ordered, ordered[1:])]


def legend():
    return "Gauge  level"


def dips(xs, line, minimum):
    result = []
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
            result.append((start, i - 1, deficit))
    return result


def turns(xs):
    result = []
    i = 0
    while i < len(xs):
        start = i
        while i + 1 < len(xs) and xs[i + 1] == xs[i]:
            i += 1
        if start and i + 1 < len(xs):
            if (xs[start - 1] < xs[i]) == (xs[i + 1] < xs[i]):
                result.append(i)
        i += 1
    return result


def survey(xs, count):
    best = None
    freq = {}
    start = 0
    for end, value in enumerate(xs):
        freq[value] = freq.get(value, 0) + 1
        while len(freq) > count:
            old = xs[start]
            freq[old] -= 1
            if not freq[old]:
                del freq[old]
            start += 1
        if start <= end and (best is None or end - start > best[1] - best[0]):
            best = start, end
    return best


def match(xs, target):
    latest = {0: 0}
    total = 0
    best = None
    for end, value in enumerate(xs):
        total += value
        start = latest.get(total - target)
        if start is not None and (best is None or end - start < best[1] - best[0]):
            best = start, end
        latest[total] = end + 1
    return best


def crossings(xs, line):
    result = []
    previous = None
    for i, value in enumerate(xs):
        if value == line:
            continue
        above = value > line
        if previous is not None and previous != above:
            result.append(i)
        previous = above
    return result


def gates(xs, count):
    if 2 * count > len(xs):
        return None
    # Best totals over each prefix for the previous number of pairs.
    previous = [0] * (len(xs) + 1)
    for pairs in range(1, count + 1):
        current = [None] * (len(xs) + 1)
        for size in range(2 * pairs, len(xs) + 1):
            take = previous[size - 2] + xs[size - 2] + xs[size - 1]
            skip = current[size - 1]
            current[size] = take if skip is None else max(take, skip)
        previous = current
    return previous[-1]


def drain(xs, width):
    result = []
    for start in range(len(xs) - width + 1):
        window = sorted(xs[start:start + width])
        median = window[width // 2]
        result.append(sum(abs(value - median) for value in window))
    return result
